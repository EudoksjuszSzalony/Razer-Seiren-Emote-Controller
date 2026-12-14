import unittest
from tools.verify_audited_payload import verify

class TestAuditedPayload(unittest.TestCase):
    def test_exact_and_reject_drift(self):
        baseline = {"_internal/python313.dll": "a"}
        items = [{"path": name, "sha256": digest} for name, digest in
                 {**baseline, "SeirenEmoteController.exe":"new", "SECUpdateHelper.exe":"new"}.items()]
        self.assertEqual(verify({"packaged_binaries": items}, baseline), 1)
        for bad in (items + [{"path":"_internal/unknown.dll","sha256":"b"}],
                    [dict(i, sha256="b") for i in items],
                    items[1:], items + [items[0]]):
            with self.assertRaises(ValueError):
                verify({"packaged_binaries": bad}, baseline)
