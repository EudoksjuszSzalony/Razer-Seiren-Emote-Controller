# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT))
from tools.vc_runtime_policy import strip_toc

a = Analysis(
    [str(ROOT / 'sec_update_helper.py')],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / 'VERSION'), '.'), (str(ROOT / 'update_public.pem'), '.')],
    hiddenimports=collect_submodules('truststore'),
    noarchive=False,
)
a.binaries = strip_toc(a.binaries)
a.datas = strip_toc(a.datas)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [],
          name='SECUpdateHelper', debug=False, strip=False, upx=True,
          console=False)
