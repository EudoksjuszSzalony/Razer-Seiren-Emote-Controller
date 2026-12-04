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
