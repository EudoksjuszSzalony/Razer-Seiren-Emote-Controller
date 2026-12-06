"""Generate an Ed25519 release key or sign the exact installer. Run on a trusted PC."""
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import sec_update as u

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='cmd',required=True)
    g=sub.add_parser('keygen');g.add_argument('private',type=Path);g.add_argument('public',type=Path)
    s=sub.add_parser('sign');s.add_argument('private',type=Path);s.add_argument('installer',type=Path);s.add_argument('--public',type=Path,default=u.PUBLIC)
    ci=sub.add_parser('sign-ci');ci.add_argument('installer',type=Path);ci.add_argument('--public',type=Path,default=u.PUBLIC)
    a=p.parse_args()
    if a.cmd=='keygen':
        if a.private.exists() or a.public.exists():raise SystemExit('Refusing to overwrite key')
        password=getpass.getpass('New private key passphrase: ').encode()
        if len(password)<12 or password!=getpass.getpass('Repeat passphrase: ').encode():raise SystemExit('Passphrase mismatch or too short')
        k=Ed25519PrivateKey.generate()
        with a.private.open('xb') as f:f.write(k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(password)))
        with a.public.open('xb') as f:f.write(k.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
        return
    if a.cmd=='sign-ci':
        # Read only from the approved environment; never write the key to disk.
        private=os.environ.pop('SEC_UPDATE_PRIVATE_KEY','').encode()
        password=os.environ.pop('SEC_UPDATE_PASSPHRASE','').encode()
        if not private or not password:raise SystemExit('Missing signing environment secrets')
    else:
        private=a.private.read_bytes()
        password=getpass.getpass('Private key passphrase: ').encode()
    try:
        k=serialization.load_pem_private_key(private,password=password)
    except (ValueError,TypeError):
        raise SystemExit('Cannot decrypt release signing key') from None
    if not isinstance(k,Ed25519PrivateKey):raise SystemExit('Expected Ed25519 signing key')
    pub=k.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo)
    expected=serialization.load_pem_public_key(a.public.read_bytes())
    if not isinstance(expected,type(k.public_key())) or pub!=expected.public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo):raise SystemExit('Public key mismatch')
    v=u.current_version();size=a.installer.stat().st_size
    if a.installer.name!='SeirenEmoteController_Setup_'+v+'.exe' or not 1<=size<=u.MAX_INSTALLER:raise SystemExit('Invalid installer')
    with a.installer.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    raw=json.dumps(dict(format='sec-update-v1',project=u.REPO,version=v,platform='windows-x64',asset=a.installer.name,size=size,sha256=digest),sort_keys=True,separators=(',',':')).encode()
    for name,data in ((u.MANIFEST,raw),(u.SIGNATURE,k.sign(raw))):
        with (a.installer.parent/name).open('xb') as f:f.write(data)
    print('Signed manifest created; upload both files with the exact installer.')
if __name__=='__main__':main()
