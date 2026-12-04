"""USM v1 private report builder. No network, filesystem collection or automatic upload."""
import base64
import io
import json
import platform
import re
import sys
import uuid
import zipfile
import os
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAX_ZIP = 1_000_000
MAX_TEXT = 8000

def bounded(value, limit, required=True):
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError('Invalid text field')
    return value

def collect_system():
    """Explicit allowlist; never read environment variables, hostname, paths or logs."""
    return {'os':platform.system(), 'os_release':platform.release(),
            'architecture':platform.machine(), 'python':platform.python_version()}

def build_report(*, title, description, app_version, email='', include_system=False):
    """Return exact reviewable data. User-entered text is not automatically scrubbed."""
    data={'title':bounded(title,160), 'description':bounded(description,MAX_TEXT),
          'app_version':bounded(app_version,80), 'email':bounded(email,254,False)}
    if include_system:
        data['system']=collect_system()
    return data

def pack_report(report, files=None):
    encoded=json.dumps(report,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    extra={name:json.dumps(value,ensure_ascii=False,separators=(',',':')).encode('utf-8') for name,value in (files or {}).items()}
    if set(extra)-{'system.json','application.json','events.json','errors.json','playback.json','crash.json'} or len(encoded)+sum(map(len,extra.values()))>64_000: raise ValueError('Report metadata too large or invalid files')
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('report.json',encoded)
        for name,value in extra.items(): z.writestr(name,value)
    result=stream.getvalue()
    if len(result)>MAX_ZIP: raise ValueError('Report archive too large')
    return result

def encrypt_report(report, public_pem, *, project='seiren', kid='seiren-2026-01', files=None):
    if not re.fullmatch(r'[a-z0-9_-]{1,64}',project) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',kid):
        raise ValueError('Invalid project or key ID')
    public=serialization.load_pem_public_key(public_pem)
    if not isinstance(public,rsa.RSAPublicKey) or public.key_size!=3072:
        raise ValueError('Expected pinned RSA-3072 public key')
    report_id=str(uuid.uuid4())
    key=AESGCM.generate_key(bit_length=256)
    nonce=os.urandom(12)
    aad=f'USM1|{project}|{report_id}|{kid}'.encode()
    encrypted=AESGCM(key).encrypt(nonce,pack_report(report,files),aad)
    wrapped=public.encrypt(key,padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
    enc=lambda b:base64.b64encode(b).decode('ascii')
    return {'id':report_id,'project':project,'kind':'report',
            'payload':{'v':1,'kid':kid,'key':enc(wrapped),'nonce':enc(nonce),'data':enc(encrypted)}}

def export_envelope(path, envelope):
    # Exclusive creation; never silently overwrite an existing report.
    with open(path,'x',encoding='utf-8') as f:
        json.dump(envelope,f,separators=(',',':'),ensure_ascii=True)
