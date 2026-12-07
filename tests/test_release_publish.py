import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import sec_update as u
from tools import publish_release as p


class ReleasePublishingTests(unittest.TestCase):
    def test_ci_signing_and_wrong_passphrase(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            key=Ed25519PrivateKey.generate()
            password=b'test-only-password'
            pem=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(password))
            pub=root/'public.pem'
            pub.write_bytes(key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
            setup=root/('SeirenEmoteController_Setup_'+u.current_version()+'.exe')
            setup.write_bytes(b'fake installer for unit test')
            env={**os.environ,'SEC_UPDATE_PRIVATE_KEY':pem.decode(),'SEC_UPDATE_PASSPHRASE':'wrong'}
            cmd=[sys.executable,str(p.ROOT/'tools/sign_update.py'),'sign-ci',str(setup),'--public',str(pub)]
            bad=subprocess.run(cmd,env=env,capture_output=True)
            self.assertNotEqual(bad.returncode,0)
            self.assertFalse((root/u.MANIFEST).exists())
            env['SEC_UPDATE_PASSPHRASE']=password.decode()
            good=subprocess.run(cmd,env=env,capture_output=True)
            self.assertEqual(good.returncode,0,good.stderr.decode())
            m=u.validate_manifest((root/u.MANIFEST).read_bytes(),(root/u.SIGNATURE).read_bytes(),'0.0.0',pub,expected=u.current_version())
            u.verify_file(setup,m)
            self.assertNotIn(pem,good.stdout+good.stderr)
            self.assertNotIn(password,good.stdout+good.stderr)

    def test_studio_release_gate_fails_closed(self):
        with tempfile.TemporaryDirectory() as d, patch.object(p, "ROOT", Path(d)):
            root = Path(d)
            (root / "docs").mkdir()
            gate = root / "docs/RELEASE_2.0.0_GATE.json"
            p.require_redistribution_review("1.2.1")
            with self.assertRaises(FileNotFoundError):
                p.require_redistribution_review("2.0.0")
            gate.write_text('{"version":"2.0.0","redistribution_review":"pending"}')
            with self.assertRaises(ValueError):
                p.require_redistribution_review("2.0.0")
            gate.write_text('{"version":"2.0.0","redistribution_review":"approved","corresponding_source":"verified","source_asset_verification":"verified","source_bundle_sha256":"sha256:' + "a" * 64 + '"}')
            p.require_redistribution_review("2.0.0")

    def draft(self, v="1.2.1"):
        d='sha256:'+'a'*64
        a={'state':'uploaded','digest':d,'size':2000000}
        r={'tag_name':'v'+v,'draft':True,'prerelease':False,'target_commitish':'b'*40,'assets':[
            dict(a,name='SeirenEmoteController_Setup_'+v+'.exe'),dict(a,name=p.ALIAS)]}
        return r,v,d

    def test_draft_requires_exact_digest_and_target(self):
        r,v,d=self.draft()
        self.assertEqual(p.check_release(r,v,'b'*40,d),d)
        with self.assertRaises(ValueError):p.check_release(r,v,'c'*40,d)
        r['assets'][1]['digest']='sha256:'+'c'*64
        with self.assertRaises(ValueError):p.check_release(r,v,'b'*40,d)

    def test_studio_source_bundle_must_match_reviewed_digest(self):
        r, v, d = self.draft("2.0.0")
        source_digest = "sha256:" + "c" * 64
        with patch.object(p, "require_redistribution_review", return_value=source_digest):
            with self.assertRaisesRegex(ValueError, "source bundle"):
                p.check_release(r, v, "b" * 40, d)
            r["assets"].append({"name": "SeirenEmoteController_Source_2.0.0.zip",
                                "state": "uploaded", "digest": source_digest, "size": 5000000})
            self.assertEqual(p.check_release(r, v, "b" * 40, d), d)
            r["assets"][-1]["digest"] = "sha256:" + "d" * 64
            with self.assertRaisesRegex(ValueError, "source bundle"):
                p.check_release(r, v, "b" * 40, d)

    def test_published_release_never_modified(self):
        r,v,d=self.draft()
        r['draft']=False
        with self.assertRaises(ValueError):p.check_release(r,v,'b'*40,d)
        with self.assertRaises(ValueError):p.check_newer([r],v)

    def test_download_rejects_mismatched_ci_artifact(self):
        r,v,d=self.draft()
        env={'RELEASE_VERSION':v,'RELEASE_ID':'1','RELEASE_TARGET':'b'*40,'RELEASE_DIGEST':d,'BUILD_RUN_ID':'2'}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,env), patch.object(p,'releases',return_value=[r]), patch.object(p,'api',return_value=r), patch.object(p,'gh'), patch.object(p,'digest',return_value='sha256:'+'c'*64), patch.object(p,'context',return_value=(v,'1','b'*40,d,'2')):
            with self.assertRaisesRegex(ValueError,'differs from successful CI artifact'):
                p.download(Path(tmp)/'stage')
