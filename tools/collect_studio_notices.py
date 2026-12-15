"""Create a conservative build-environment notice bundle; not a legal certification."""
import argparse
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]


def collect(package):
    package = Path(package).resolve()
    if not (package / "SeirenEmoteController.exe").is_file():
        raise ValueError("Expected a freshly frozen Studio directory")
    target = package / "Licenses"
    target.mkdir(exist_ok=False)
    shutil.copy2(ROOT / "LICENSE", target / "GPL-3.0.txt")
    for file in (ROOT / "licenses").glob("*.txt"):
        shutil.copy2(file, target / file.name)
    shutil.copy2(ROOT / "docs/THIRD_PARTY_NOTICES.md", target / "README.md")
    python_root = Path(sys.base_prefix)
    python_notice = python_root / "LICENSE.txt"
    if python_notice.is_file():
        shutil.copy2(python_notice, target / "Python-runtime-LICENSE.txt")
    elif sys.platform == "win32":
        raise FileNotFoundError("Missing CPython runtime LICENSE.txt")
    for notice in ("tcl/tcl8.6/license.terms", "tcl/tk8.6/license.terms"):
        source = python_root / notice
        if source.is_file():
            shutil.copy2(source, target / (source.parent.name + "-license.terms"))
    records = []
    for dist in sorted(metadata.distributions(), key=lambda d: d.metadata["Name"].lower()):
        name = dist.metadata["Name"]
        folder = target / "Python-distributions" / re.sub(r"[^a-zA-Z0-9_.-]", "_", name)
        files = []
        for entry in dist.files or ():
            parts = entry.parts
            if not any("license" in part.lower() or "licence" in part.lower() or
                       part.lower().startswith(("copying", "notice", "copyright")) or part.lower() == "sboms" for part in parts):
                continue
            source = Path(dist.locate_file(entry))
            if not source.is_file() or source.suffix.lower() in (".py", ".pyc", ".dll", ".exe", ".pyd"):
                continue
            # Never copy arbitrary file types or traverse outside the destination.
            if source.suffix.lower() not in ("", ".txt", ".md", ".rst", ".html", ".json", ".apache", ".bsd", ".mit", ".terms", ".lgpl", ".gpl"):
                continue
            relative = Path(*[re.sub(r"[^a-zA-Z0-9_.-]", "_", part) for part in parts if part not in (".", "..")])
            destination = folder / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            files.append(destination.relative_to(target).as_posix())
        records.append({"name": name, "version": dist.version,
                        "license_expression": dist.metadata.get("License-Expression"),
                        "license_classifiers": [c for c in dist.metadata.get_all("Classifier", []) if c.startswith("License ::")],
                        "notice_files": sorted(files)})
    # Include a binary inventory, not a claim that all build wheels are shipped.
    binaries = []
    for p in sorted(package.rglob("*")):
        if p.is_file() and p.suffix.lower() in (".dll", ".exe", ".pyd"):
            with p.open("rb") as handle:
                digest = hashlib.file_digest(handle, "sha256").hexdigest()
            binaries.append({"path": p.relative_to(package).as_posix(), "sha256": digest})
    (target / "build-inventory.json").write_text(json.dumps(
        {"python": sys.version, "build_environment_distributions": records,
         "packaged_binaries": binaries}, indent=2), encoding="utf-8")
    print(f"Notice bundle: {len(records)} build distributions, {len(binaries)} binaries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path)
    collect(parser.parse_args().package)
