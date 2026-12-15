"""Verify the reviewed source archive against the actual release checkout."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile

from tools.publish_release import require_redistribution_review

ROOT = Path(__file__).resolve().parents[1]

def files(archive):
    names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
    if len(names) != len(set(names)):
        raise ValueError("Duplicate archive member")
    return set(names)

def verify(archive, version, root=ROOT):
    archive = Path(archive)
    expected = require_redistribution_review(version)
    with archive.open("rb") as stream:
        if "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError("Reviewed source archive digest mismatch")
    with zipfile.ZipFile(archive) as source:
        names = files(source)
        manifest = json.loads(source.read("SHA256SUMS.json"))
        if set(manifest) != names - {"SHA256SUMS.json"}:
            raise ValueError("Incomplete source archive manifest")
        for name, digest in manifest.items():
            with source.open(name) as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError("Source member digest mismatch: " + name)
        committed = subprocess.check_output(["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive", "--format=zip", "HEAD"], cwd=root)
        with zipfile.ZipFile(io.BytesIO(source.read("SEC-source.zip"))) as supplied, zipfile.ZipFile(io.BytesIO(committed)) as checkout:
            # Approval metadata must be finalized after the archive hash is known.
            # No executable code, build scripts or VERSION may differ.
            gate = "docs/RELEASE_" + version + "_GATE.json"
            if files(supplied) != files(checkout):
                raise ValueError("Application source file set differs from release checkout")
            for name in sorted(files(checkout) - {gate}):
                if supplied.read(name) != checkout.read(name):
                    raise ValueError("Application source differs from release checkout: " + name)
            if supplied.read("VERSION").decode("ascii").strip() != version:
                raise ValueError("Source archive VERSION differs from release")
    return expected.removeprefix("sha256:")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path)
    p.add_argument("version")
    a = p.parse_args()
    print(verify(a.archive, a.version))
