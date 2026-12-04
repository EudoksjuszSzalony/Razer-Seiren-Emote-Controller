"""SEC stable update protocol. No unsigned installer is ever executable."""
import hashlib
import json
import re
import ssl
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path
import truststore
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

REPO='EudoksjuszSzalony/Razer-Seiren-Emote-Controller'
API='https://api.github.com/repos/'+REPO+'/releases/latest'
ROOT=Path(__file__).resolve().parent
PUBLIC=ROOT/'update_public.pem'
MAX_INSTALLER=300*1024*1024
MANIFEST='sec-update.json'
SIGNATURE='sec-update.sig'

def version(value):
    if not isinstance(value,str) or not re.fullmatch(r'(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})',value):
        raise ValueError('Not a stable version')
    return tuple(map(int,value.split('.')))

def current_version():
    return (ROOT/'VERSION').read_text(encoding='ascii').strip()

def asset_url(v,name):
    version(v)
    return 'https://github.com/'+REPO+'/releases/download/v'+v+'/'+name

def allowed(url):
    u=urlsplit(url)
    return u.scheme=='https' and u.hostname in ('api.github.com','github.com','release-assets.githubusercontent.com','objects.githubusercontent.com') and not u.username and not u.password and u.port in (None,443)

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed(newurl):raise ValueError('Unexpected update redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def open_url(url):
    if not allowed(url):raise ValueError('Unexpected update URL')
    ctx=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.verify_mode=ssl.CERT_REQUIRED;ctx.check_hostname=True
    opener=urllib.request.build_opener(SafeRedirect(),urllib.request.HTTPSHandler(context=ctx))
    return opener.open(urllib.request.Request(url,headers={'User-Agent':'SEC-Updater/1','Accept-Encoding':'identity'}),timeout=20)

def fetch(url,limit):
    with open_url(url) as r:
        raw=r.read(limit+1)
    if len(raw)>limit:raise ValueError('Update metadata exceeds limit')
    return raw

def latest(installed):
    obj=json.loads(fetch(API,512_000))
    if obj.get('draft') is not False or obj.get('prerelease') is not False:raise ValueError('Not a stable release')
    tag=obj.get('tag_name','')
    if not tag.startswith('v'):raise ValueError('Invalid release tag')
    v=tag[1:]
    if version(v)<=version(installed):return None
    return v

def strict_object(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError('Duplicate manifest key')
        result[k]=v
    return result

def validate_manifest(raw,sig,installed,public=PUBLIC,expected=None):
    if len(raw)>4096 or len(sig)!=64:raise ValueError('Invalid manifest length')
    key=serialization.load_pem_public_key(Path(public).read_bytes())
    if not isinstance(key,Ed25519PublicKey):raise ValueError('Invalid signing key')
    key.verify(sig,raw)
    m=json.loads(raw,object_pairs_hook=strict_object)
    if set(m)!={'format','project','version','platform','asset','size','sha256'} or m['format']!='sec-update-v1' or m['project']!=REPO or m['platform']!='windows-x64':
        raise ValueError('Invalid update manifest')
    v=m['version']
    if version(v)<=version(installed) or expected is not None and v!=expected:raise ValueError('Version mismatch or downgrade')
    if m['asset']!='SeirenEmoteController_Setup_'+v+'.exe' or type(m['size']) is not int or not 1<=m['size']<=MAX_INSTALLER or not re.fullmatch('[0-9a-f]{64}',m['sha256']):
        raise ValueError('Invalid installer metadata')
    return m

def verify_file(path,m):
    path=Path(path)
    if not path.is_file() or path.stat().st_size!=m['size']:raise ValueError('Installer size mismatch')
    with path.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=m['sha256']:raise ValueError('Installer hash mismatch')

def stage(v,installed,directory):
    raw=fetch(asset_url(v,MANIFEST),4096)
    sig=fetch(asset_url(v,SIGNATURE),64)
    m=validate_manifest(raw,sig,installed,expected=v)
    directory=Path(directory)
    target=directory/m['asset']
    total=0;digest=hashlib.sha256()
    with open_url(asset_url(v,m['asset'])) as r,target.open('xb') as f:
        while chunk:=r.read(256*1024):
            total+=len(chunk)
            if total>m['size']:raise ValueError('Installer exceeds signed size')
            digest.update(chunk);f.write(chunk)
    if total!=m['size'] or digest.hexdigest()!=m['sha256']:raise ValueError('Installer integrity failure')
    (directory/MANIFEST).write_bytes(raw)
    (directory/SIGNATURE).write_bytes(sig)
    return m
