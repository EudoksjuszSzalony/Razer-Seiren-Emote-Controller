import tempfile
import unittest
from pathlib import Path
from tools.vc_runtime_policy import is_vc_runtime, strip_toc, strip_tree


class TestVCRuntimePolicy(unittest.TestCase):
    def test_match_only_runtime(self):
        for name in ("VCRUNTIME140.dll", "PySide6/MSVCP140_1.dll",
                     r"shiboken6\VCRUNTIME140_1.dll", "concrt140.dll"):
            self.assertTrue(is_vc_runtime(name))
        for name in ("Qt6Core.dll", "python313.dll", "vcruntime140.txt"):
            self.assertFalse(is_vc_runtime(name))

    def test_toc_and_tree(self):
        keep = ("python313.dll", "source", "BINARY")
        self.assertEqual(strip_toc([keep, ("VCRUNTIME140.dll", "source", "BINARY")]), [keep])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "VCRUNTIME140.dll").touch()
            (root / "python313.dll").touch()
            strip_tree(root)
            self.assertFalse((root / "VCRUNTIME140.dll").exists())
            self.assertTrue((root / "python313.dll").exists())
