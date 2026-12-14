"""Integrate reviewed-source notice files from a checksum-pinned audit archive."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

PREFIXES = {"native-notices": "Native-source-notices",
            "upstream-notices": "Upstream-source-notices"}

def install_notices(package, archive, expected):
    package, archive = Path(package), Path(archive)
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected.lower():
            raise ValueError("Source archive checksum mismatch")
    target = package / "Licenses"
    if not (target / "build-inventory.json").is_file():
        raise ValueError("Expected existing package notice inventory")
    counts = dict.fromkeys(PREFIXES, 0)
    staged = []
    with zipfile.ZipFile(archive) as z:
        manifest = json.loads(z.read("SHA256SUMS.json"))
        for name, digest in manifest.items():
            path = PurePosixPath(name)
            if not path.parts or path.parts[0] not in PREFIXES:
                continue
            # Keep machine-readable attribution and license-rule documents.
            # Only the collector metadata at the group root is not a notice.
            if len(path.parts) == 2 and path.name == "inventory.json":
                continue
            if len(path.parts) < 2 or any(p in ("..", ".") or ":" in p or "\\" in p for p in path.parts):
                raise ValueError("Unsafe notice path")
            data = z.read(name)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Notice checksum mismatch: " + name)
            filename = hashlib.sha256(name.encode("utf-8")).hexdigest()[:24] + "-" + path.name[:64]
            staged.append((target / PREFIXES[path.parts[0]] / filename, data, name))
            counts[path.parts[0]] += 1
    if not all(counts.values()):
        raise ValueError("Missing source notice group")
    for destination, data, _ in staged:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    (target / "source-notice-inventory.json").write_text(json.dumps({
        "source_archive_sha256": expected.lower(), "notice_counts": counts, "origins": {d.relative_to(target).as_posix(): n for d, _, n in staged}
    }, indent=2), encoding="utf-8")
    return counts

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("package", type=Path)
    p.add_argument("archive", type=Path)
    p.add_argument("sha256")
    a = p.parse_args()
    print(install_notices(a.package, a.archive, a.sha256))

