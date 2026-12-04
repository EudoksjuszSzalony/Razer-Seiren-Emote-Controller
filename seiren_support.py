"""Seiren support adapter: explicit preview, local encryption, browser upload."""
import json
import ssl
import urllib.error
import urllib.request
from pathlib import Path
import webbrowser
import usm_support
import truststore
import sec_telemetry_schema as telemetry_schema

COMMUNITY_URL='https://unifiedsupportmanager.adekdj74.workers.dev/'
REPORT_URL=COMMUNITY_URL+'report'
DISCUSSIONS_URL='https://github.com/EudoksjuszSzalony/Razer-Seiren-Emote-Controller/discussions'
DOCS_URL='https://github.com/EudoksjuszSzalony/Razer-Seiren-Emote-Controller#quick-start'
PUBLIC_KEY=Path(__file__).resolve().with_name('support_public.pem')
import sys
from sec_update import current_version
APP_VERSION=current_version()+('' if getattr(sys,'frozen',False) else '+support-dev')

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


def diagnostic_files(snapshot,telemetry=None,crash=None):
    files={'system.json':usm_support.collect_system(),
            'application.json':diagnostic_snapshot(**snapshot)}
    if telemetry is not None:files.update(telemetry_schema.validate_telemetry(telemetry))
    if crash is not None:
        if telemetry is None:raise ValueError('Missing current telemetry')
        files[telemetry_schema.CRASH_FILE]=telemetry_schema.validate_crash(crash)
    return files

def prepare_native(title,description,email,files,path,*,key_path=PUBLIC_KEY):
    base={'system.json','application.json'}
    full=base|telemetry_schema.TELEMETRY_FILES
    if set(files) not in (base,full,full|{telemetry_schema.CRASH_FILE}): raise ValueError('Required diagnostics missing')
    if telemetry_schema.CRASH_FILE in files:telemetry_schema.validate_crash(files[telemetry_schema.CRASH_FILE])
    if set(files)!=base:telemetry_schema.validate_telemetry({name:files[name] for name in telemetry_schema.TELEMETRY_FILES})
    report=usm_support.build_report(title=title,description=description,app_version=APP_VERSION,email=email)
    pem=Path(key_path).read_bytes()
    if len(pem)>8192: raise ValueError('Invalid support public key')
    envelope=usm_support.encrypt_report(report,pem,files=files)
    usm_support.export_envelope(path,envelope)
    return envelope

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def support_opener():
    """Use native OS certificate validation for USM only; never patch global SSL."""
    context=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.verify_mode=ssl.CERT_REQUIRED
    context.check_hostname=True
    return urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=context))

def transport_error(exc):
    """Return only exception classes and numeric OS/TLS codes, never raw messages."""
    parts=[]
    current=exc
    for _ in range(3):
        if not isinstance(current,BaseException):break
        parts.append(type(current).__name__)
        for name in ('errno','winerror','verify_code'):
            code=getattr(current,name,None)
            if type(code) is int:parts.append(f'{name}={code}')
        nested=getattr(current,'reason',None)
        if not isinstance(nested,BaseException):nested=current.__cause__
        if nested is current:break
        current=nested
    return ' / '.join(parts)

def health_probe():
    """Read-only connectivity test with the same HTTPS stack as report uploads."""
    phase='HTTPS connect'
    try:
        req=urllib.request.Request(COMMUNITY_URL+'api/health',
            headers={'User-Agent':'SeirenEmoteController-Support/1.1'})
        with support_opener().open(req,timeout=20) as response:
            phase='read response'
            raw=response.read(4096)
            phase='decode response'
            result=json.loads(raw)
            if response.status==200 and isinstance(result,dict) and result.get('service')=='usm':
                return True,'HTTP 200; submissions '+('enabled' if result.get('submissionsEnabled') is True else 'closed')
            return False,'Unexpected health receipt'
    except urllib.error.HTTPError as exc:
        return False,'Health HTTP '+str(exc.code)
    except Exception as exc:
        return False,phase+': '+transport_error(exc)

def submit_native(envelope,token):
    """Fixed HTTPS destination; no redirects, no secrets, exact receipt check."""
    if not isinstance(token,str) or not 1<=len(token)<=2048: raise ValueError('Invalid verification token')
    phase='prepare HTTPS request'
    try:
        request=urllib.request.Request(COMMUNITY_URL+'api/submit',
            data=json.dumps({**envelope,'token':token},separators=(',',':')).encode('utf-8'),
            headers={'Content-Type':'application/json','User-Agent':'SeirenEmoteController-Support/1.1'},method='POST')
        phase='HTTPS submit'
        with support_opener().open(request,timeout=20) as response:
            phase='read receipt'
            raw=response.read(4096)
            phase='decode receipt'
            result=json.loads(raw)
            if response.status==202 and isinstance(result,dict) and result.get('id')==envelope['id'] and result.get('status')=='queued': return True,'Report queued successfully.'
            return False,'Unexpected receipt (HTTP '+str(response.status)+'). Retry uses the same reference.'
    except urllib.error.HTTPError as exc:
        return False,{400:'Report rejected (400).',403:'Security verification rejected (403).',409:'Reference conflict (409).',429:'Submission limit reached (429).',503:'Service unavailable (503).'}.get(exc.code,'HTTP error '+str(exc.code))
    except Exception as exc:
        return False,'Delivery not confirmed. '+phase+': '+transport_error(exc)+'. Retry uses the same reference.'
