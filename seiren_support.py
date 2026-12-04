"""Seiren support adapter: explicit preview, local encryption, browser upload."""
import json
from pathlib import Path
import webbrowser
import usm_support

COMMUNITY_URL='https://unifiedsupportmanager.adekdj74.workers.dev/'
REPORT_URL=COMMUNITY_URL+'report'
DISCUSSIONS_URL='https://github.com/EudoksjuszSzalony/Razer-Seiren-Emote-Controller/discussions'
DOCS_URL='https://github.com/EudoksjuszSzalony/Razer-Seiren-Emote-Controller#quick-start'
PUBLIC_KEY=Path(__file__).resolve().with_name('support_public.pem')
APP_VERSION='1.1.0+support-dev'

def diagnostic_snapshot(*, backend, connected, playing):
    """Only passive, allowlisted values. No paths, hardware queries or raw logs."""
    return {
        'backend': backend if backend in ('hid','openrgb') else 'unknown',
        'connected': connected is True,
        'playing': playing is True,
    }

def build_report(title,description,email='',*,include_system=False,snapshot=None):
    if snapshot is not None:
        safe=diagnostic_snapshot(backend=snapshot.get('backend'),connected=snapshot.get('connected'),playing=snapshot.get('playing'))
        description=usm_support.bounded(description,usm_support.MAX_TEXT)
        description+='\n\nApplication diagnostics (opt-in):\n'+json.dumps(safe,indent=2)
    return usm_support.build_report(title=title,description=description,
        app_version=APP_VERSION,email=email,include_system=include_system)

def export_report(report,path,*,key_path=PUBLIC_KEY):
    # The normal GUI never accepts a user-supplied key or downloads one.
    pem=Path(key_path).read_bytes()
    if len(pem)>8192: raise ValueError('Invalid support public key')
    envelope=usm_support.encrypt_report(report,pem)
    usm_support.export_envelope(path,envelope)
    return envelope['id']

def open_link(name):
    urls={'community':COMMUNITY_URL,'report':REPORT_URL,'discussions':DISCUSSIONS_URL,'docs':DOCS_URL}
    return webbrowser.open(urls[name])


def diagnostic_files(snapshot):
    return {'system.json':usm_support.collect_system(),
            'application.json':diagnostic_snapshot(**snapshot)}

def prepare_native(title,description,email,files,path,*,key_path=PUBLIC_KEY):
    if set(files)!={'system.json','application.json'}: raise ValueError('Required diagnostics missing')
    report=usm_support.build_report(title=title,description=description,app_version=APP_VERSION,email=email)
    pem=Path(key_path).read_bytes()
    if len(pem)>8192: raise ValueError('Invalid support public key')
    envelope=usm_support.encrypt_report(report,pem,files=files)
    usm_support.export_envelope(path,envelope)
    return envelope

class NoRedirect(__import__('urllib.request',fromlist=['HTTPRedirectHandler']).HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def submit_native(envelope,token):
    """Fixed HTTPS destination; no redirects, no secrets, exact receipt check."""
    import urllib.request
    import urllib.error
    if not isinstance(token,str) or not 1<=len(token)<=2048: raise ValueError('Invalid verification token')
    request=urllib.request.Request(COMMUNITY_URL+'api/submit',
        data=json.dumps({**envelope,'token':token},separators=(',',':')).encode('utf-8'),
        headers={'Content-Type':'application/json','User-Agent':'SeirenEmoteController-Support/1.1'},method='POST')
    try:
        with urllib.request.build_opener(NoRedirect()).open(request,timeout=20) as response:
            result=json.loads(response.read(4096))
            if response.status==202 and result.get('id')==envelope['id'] and result.get('status')=='queued': return True,'Report queued successfully.'
            return False,'Delivery not confirmed.'
    except urllib.error.HTTPError as exc:
        return False,{400:'Report rejected (400).',403:'Security verification rejected (403).',409:'Reference conflict (409).',429:'Submission limit reached (429).',503:'Service unavailable (503).'}.get(exc.code,'HTTP error '+str(exc.code))
    except Exception:
        return False,'Delivery not confirmed. Retry uses the same reference.'
