import hashlib,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import sec_update as u

class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.key=Ed25519PrivateKey.generate()
        self.pub=self.root/'public.pem'
        self.pub.write_bytes(self.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
        self.data=b'Fake installer bytes; never execute.'
        self.m=dict(format='sec-update-v1',project=u.REPO,version='1.2.0',platform='windows-x64',asset='SeirenEmoteController_Setup_1.2.0.exe',size=len(self.data),sha256=hashlib.sha256(self.data).hexdigest())
    def tearDown(self):self.temp.cleanup()
    def signed(self,m=None):
        raw=json.dumps(m or self.m).encode()
        return raw,self.key.sign(raw)
    def test_versions(self):
        self.assertGreater(u.version('1.10.0'),u.version('1.2.0'))
        for x in ('1.2.0-rc1','01.2.0','1.2','1.2.0+build','../1.2.0'):
            with self.assertRaises(ValueError):u.version(x)
    def test_stable_release_only(self):
        with patch.object(u,'fetch',return_value=b'{"draft":false,"prerelease":false,"tag_name":"v1.2.0"}'):
            self.assertEqual(u.latest('1.1.0'),'1.2.0')
            self.assertIsNone(u.latest('1.2.0'));self.assertIsNone(u.latest('2.0.0'))
        with patch.object(u,'fetch',return_value=b'{"draft":false,"prerelease":true,"tag_name":"v1.2.0"}'):
            with self.assertRaises(ValueError):u.latest('1.1.0')
    def test_signed_manifest_and_file(self):
        raw,sig=self.signed()
        self.assertEqual(u.validate_manifest(raw,sig,'1.1.0',self.pub),self.m)
        path=self.root/self.m['asset'];path.write_bytes(self.data)
        u.verify_file(path,self.m)
        path.write_bytes(b'X'*len(self.data))
        with self.assertRaises(ValueError):u.verify_file(path,self.m)
        with self.assertRaises(InvalidSignature):u.validate_manifest(raw+b' ',sig,'1.1.0',self.pub)
        with self.assertRaises(ValueError):u.validate_manifest(raw,sig,'1.2.0',self.pub)
        with self.assertRaises(ValueError):u.validate_manifest(raw,sig,'1.1.0',self.pub,expected='1.3.0')
        with self.assertRaises(FileNotFoundError):u.validate_manifest(raw,sig,'1.1.0',self.root/'missing')
    def test_signed_but_invalid_metadata(self):
        for delta in ({'asset':'../bad.exe'},{'size':True},{'size':u.MAX_INSTALLER+1},{'project':'other'},{'platform':'linux'},{'sha256':'bad'}):
            raw,sig=self.signed({**self.m,**delta})
            with self.assertRaises(ValueError):u.validate_manifest(raw,sig,'1.1.0',self.pub)
    def test_hosts(self):
        self.assertTrue(u.allowed('https://release-assets.githubusercontent.com/path'))
        for url in ('http://github.com/x','https://github.com.evil.invalid/x','https://user@github.com/x','https://github.com:444/x'):
            self.assertFalse(u.allowed(url))
    def test_stage_download_integrity(self):
        raw,sig=self.signed()
        original=u.validate_manifest
        with patch.object(u,'fetch',side_effect=[raw,sig]),patch.object(u,'validate_manifest',side_effect=lambda a,b,c,expected=None:original(a,b,c,self.pub,expected)),patch.object(u,'open_url',return_value=io.BytesIO(self.data)):
            self.assertEqual(u.stage('1.2.0','1.1.0',self.root),self.m)
        self.assertEqual((self.root/self.m['asset']).read_bytes(),self.data)
        self.assertEqual((self.root/u.SIGNATURE).read_bytes(),sig)

    def test_missing_signature_does_not_download_exe(self):
        from urllib.error import HTTPError
        with patch.object(u,'fetch',side_effect=[b'manifest',HTTPError(u.API,404,'missing',{},None)]),patch.object(u,'open_url') as download:
            with self.assertRaises(HTTPError):u.stage('1.2.0','1.1.0',self.root)
            download.assert_not_called()

    def test_truncated_download_rejected(self):
        raw,sig=self.signed()
        original=u.validate_manifest
        with patch.object(u,'fetch',side_effect=[raw,sig]),patch.object(u,'validate_manifest',side_effect=lambda a,b,c,expected=None:original(a,b,c,self.pub,expected)),patch.object(u,'open_url',return_value=io.BytesIO(self.data[:-1])):
            with self.assertRaises(ValueError):u.stage('1.2.0','1.1.0',self.root)
        self.assertFalse((self.root/u.SIGNATURE).exists())
