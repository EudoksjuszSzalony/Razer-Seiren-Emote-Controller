"""Display-only UI preview build identity; production VERSION stays untouched."""
from pathlib import Path


def is_stable_build(root: Path) -> bool:
    """Only a packaged release marker on a 2.x-or-newer version is stable."""
    root = Path(root)
    if not (root / "sec2" / "STABLE_BUILD").is_file():
        return False
    base = (root / "VERSION").read_text(encoding="utf-8").strip()
    return int(base.split(".")[0]) >= 2


def preview_version(root: Path) -> str:
    root = Path(root)
    base = (root / "VERSION").read_text(encoding="utf-8").strip()
    if is_stable_build(root):
        return base
    build = int((root / "sec2" / "PREVIEW_BUILD").read_text(encoding="utf-8").strip())
    if not base or build < 1:
        raise ValueError("Invalid SEC 2.0 preview version")
    return f"{base}-{build}"
