import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools import verify_source_bundle as v
from tools import stage_reviewed_installer as s

def zipped(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return stream.getvalue()

class ReviewedSourceTests(unittest.TestCase):
    def test_exact_checkout_except_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            gate = "docs/RELEASE_2.0.0_GATE.json"
            files = {"VERSION": b"2.0.0\n", "app.py": b"pass", gate: b"pending"}
            checkout = zipped(dict(files, **{gate: b"approved"}))
            payload = {"SEC-source.zip": zipped(files), "README.txt": b"source"}
            payload["SHA256SUMS.json"] = json.dumps({k: hashlib.sha256(x).hexdigest() for k, x in payload.items()}).encode()
            source = root / "source.zip"
            source.write_bytes(zipped(payload))
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            with patch.object(v, "require_redistribution_review", return_value="sha256:" + digest):
                with patch.object(v.subprocess, "check_output", return_value=checkout):
                    self.assertEqual(v.verify(source, "2.0.0", root), digest)
                with patch.object(v.subprocess, "check_output", return_value=zipped(dict(files, **{"app.py": b"changed"}))):
                    with self.assertRaisesRegex(ValueError, "differs"):
                        v.verify(source, "2.0.0", root)
            with patch.object(v, "require_redistribution_review", return_value="sha256:" + "0"*64):
                with self.assertRaisesRegex(ValueError, "digest mismatch"):
                    v.verify(source, "2.0.0", root)

    def test_stage_refuses_changed_asset(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            setup = path / "SeirenEmoteController_Setup_2.0.0.exe"
            alias = path / s.p.ALIAS
            setup.write_bytes(b"a" * 1000000)
            alias.write_bytes(setup.read_bytes())
            source = "SeirenEmoteController_Source_2.0.0.zip"
            digest = "sha256:" + "a"*64
            draft = dict(id=1, tag_name="v2.0.0", draft=True, prerelease=False, target_commitish="b"*40, assets=[
                dict(name=source, state="uploaded", digest=digest),
                dict(name=setup.name, state="uploaded", digest="sha256:"+"c"*64)])
            with patch.object(s.p, "require_redistribution_review", return_value=digest), patch.object(s.p, "releases", return_value=[draft]), patch.object(s.p, "api", return_value=draft), patch.object(s.p, "gh") as upload:
                with self.assertRaisesRegex(ValueError, "overwrite"):
                    s.stage("2.0.0", "b"*40, setup, alias)
                upload.assert_not_called()
