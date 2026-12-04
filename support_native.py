"""Local report form and embedded Turnstile in one SEC-owned WebView2 window."""
import html
import json
import tempfile
import threading
import time
from pathlib import Path
import seiren_support as support

CHALLENGE=support.COMMUNITY_URL+'desktop-challenge'
STYLE="""<style>body{background:#181b1e;color:#edf0ee;font:15px Segoe UI,sans-serif;margin:0;padding:24px}h1{font-size:23px;margin:0 0 12px;color:#51d037}label{display:block;margin:10px 0 4px}input:not([type=checkbox]),textarea{box-sizing:border-box;width:100%;background:#292d30;color:#edf0ee;border:1px solid #52585c;border-radius:4px;padding:8px;font:inherit}textarea{resize:vertical;min-height:110px}fieldset{border:1px solid #42474b;border-radius:5px;margin:16px 0;padding:12px}summary{cursor:pointer;color:#a8dea1}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#292d30;padding:10px}button{background:#51d037;color:#142010;border:0;border-radius:4px;padding:10px 18px;font:600 15px Segoe UI;cursor:pointer}button:disabled{opacity:.5}small,p{color:#c1c8c3}.error{color:#ffc49b}</style>"""
CSP='<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
def page(content):
    return '<!doctype html><html lang="en"><meta charset="utf-8">'+CSP+STYLE+'<body>'+content+'</body></html>'
def esc(value):return html.escape(str(value),quote=True)

def form_page(files,error='',draft=None):
    draft=draft or {}
    attachments=''.join('<details><summary><input type="checkbox" checked disabled> '+esc(name)+' · Preview</summary><pre>'+esc(json.dumps(value,indent=2,ensure_ascii=False))+'</pre></details>' for name,value in files.items())
    return page('<h1>Report a bug</h1><p>Private support report · no GitHub account required.</p>'
        +('<p class="error">'+esc(error)+'</p>' if error else '')
        +'<label for="title">Title</label><input id="title" maxlength="160" value="'+esc(draft.get('title',''))+'">'
        +'<label for="description">Description / steps to reproduce</label><textarea id="description" maxlength="8000">'+esc(draft.get('description',''))+'</textarea>'
        +'<label for="email">Contact email (optional)</label><input id="email" maxlength="254" value="'+esc(draft.get('email',''))+'">'
        +'<fieldset><legend>Included diagnostic files</legend>'+attachments+'</fieldset>'
        +'<small>The listed files are required for this diagnostic report. Do not enter passwords or secrets. By clicking Send, you consent to sending the description and listed files after security verification.</small><p><button id="send">Send report</button></p>'
        +"""<script>window.usmAction=null;document.getElementById('send').onclick=()=>{const v=id=>document.getElementById(id).value;const title=v('title'),description=v('description'),email=v('email');if(!title.trim()||!description.trim()){document.getElementById('title').focus();return;}window.usmAction={title,description,email};document.getElementById('send').disabled=true;};</script>""")

def result_page(ok,message,ref):
    return page('<h1>'+('Report sent' if ok else 'Report not confirmed')+'</h1><p>'+esc(message)+'</p><p>Reference: '+esc(ref)+'</p>'
        +('' if ok else '<button onclick="window.usmAction=\'retry\';this.disabled=true">Retry verification and send</button> ')
        +'<button onclick="window.usmAction=\'close\'">Close</button><script>window.usmAction=null;</script>')

def run(snapshot,telemetry=None,crash=None):
    import webview
    files=support.diagnostic_files(snapshot,telemetry,crash)
    webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER']=False
    closed=threading.Event()
    finished=threading.Event()
    window=webview.create_window('Seiren Emote Controller — Report a bug',html=form_page(files),width=720,height=790,min_size=(490,480))
    window.events.closed+=closed.set

    def poll(expression,remote=False,timeout=None):
        deadline=None if timeout is None else time.monotonic()+timeout
        while not closed.wait(.25):
            if deadline is not None and time.monotonic()>deadline:return None
            try:
                if not window.events.loaded.is_set():continue
                raw_url=window.get_current_url()
                url=str(raw_url) if raw_url is not None else 'about:blank'
                if (url==CHALLENGE if remote else url=='about:blank'):
                    # run_js avoids eval, which the hosted page's CSP disallows.
                    expected=CHALLENGE if remote else 'about:blank'
                    value=window.run_js('location.href === '+json.dumps(expected)+' ? ('+expression+') : null')
                    if value is not None:return value
            except Exception:
                if closed.is_set():return None
        return None

    def workflow():
        if window.gui.renderer!='edgechromium':
            window.load_html(page('<h1>WebView2 required</h1><p>Install Microsoft Edge WebView2 Runtime, then reopen this report window. No report was sent.</p>'));return
        with tempfile.TemporaryDirectory(prefix='SEC-USM-') as tmp:
            path=Path(tmp)/'report.usm.json'
            draft={}
            while not closed.is_set():
                raw=poll('(()=>{const a=window.usmAction || null;window.usmAction=null;return a;})()')
                if not isinstance(raw,dict):return
                draft={k:raw.get(k,'') for k in ('title','description','email')}
                try:
                    envelope=support.prepare_native(**draft,files=files,path=path)
                except Exception:
                    if path.exists():path.unlink()
                    window.load_html(form_page(files,'Could not prepare report. Check text limits and the installed support key.',draft));continue
                break
            else:return
            while not closed.is_set():
                window.load_url(CHALLENGE)
                challenge=poll('window.usmChallenge && window.usmChallenge.state !== "waiting" ? window.usmChallenge : null',remote=True,timeout=180)
                if closed.is_set():return
                if isinstance(challenge,dict) and challenge.get('state')=='ready':
                    ok,message=support.submit_native(envelope,challenge.get('token'))
                else:ok,message=False,'Security verification cancelled, failed or timed out.'
                if closed.is_set():return
                window.load_html(result_page(ok,message,envelope['id']))
                action=poll('(()=>{const a=window.usmAction || null;window.usmAction=null;return a;})()')
                if action=='retry' and not ok:continue
                if action=='close':window.destroy()
                return
    def work():
        try:workflow()
        except Exception:
            if not closed.is_set():
                try:window.load_html(page('<h1>Report unavailable</h1><p>Delivery was not confirmed. Close this window and inspect the support inbox before submitting again.</p>'))
                except Exception:pass
        finally:finished.set()
    webview.start(work,gui='edgechromium',private_mode=True,debug=False)
    closed.set()
    finished.wait(25)
