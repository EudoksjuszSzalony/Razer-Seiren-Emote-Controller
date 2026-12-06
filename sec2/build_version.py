"""Display-only UI preview build identity; production VERSION stays untouched."""
from pathlib import Path


def preview_version(root: Path) -> str:
    root = Path(root)
    base = (root / "VERSION").read_text(encoding="utf-8").strip()
    if (root / "sec2" / "STABLE_BUILD").is_file():
        return base
    build = int((root / "sec2" / "PREVIEW_BUILD").read_text(encoding="utf-8").strip())
    if not base or build < 1:
        raise ValueError("Invalid SEC 2.0 preview version")
    return f"{base}-{build}"
