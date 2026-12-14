"""Exclude Microsoft VC runtime files from SEC's Windows release payload."""
from pathlib import Path
import re

SYSTEM_UCRT = re.compile(r"^(?:ucrtbase|api-ms-win-(?:core|crt)-[a-z0-9-]+)\.dll$", re.IGNORECASE)
UNREVIEWED_OPENSSL = {"libcrypto-3-x64.dll", "libssl-3-x64.dll"}

VC_RUNTIME = re.compile(
    r"^(?:msvcp|vcruntime|vccorlib|concrt|vcomp|msvcr|vcamp)\d[^/\\]*\.dll$",
    re.IGNORECASE,
)


def is_vc_runtime(path):
    return bool(VC_RUNTIME.fullmatch(str(path).replace("\\", "/").rsplit("/", 1)[-1]))


def excluded_name(path):
    name = str(path).replace("\\", "/").rsplit("/", 1)[-1].lower()
    return is_vc_runtime(name) or bool(SYSTEM_UCRT.fullmatch(name)) or name in UNREVIEWED_OPENSSL


def check_openssl_imports(paths):
    """Never remove an unreviewed host OpenSSL library if it is a PE import."""
    from pefile import PE, DIRECTORY_ENTRY
    for path in paths:
        path = Path(path)
        if path.suffix.lower() not in {".dll", ".pyd", ".exe"} or excluded_name(path):
            continue
        if not path.is_file():
            raise ValueError(f"Cannot verify native import table: {path}")
        pe = PE(str(path), fast_load=True)
        try:
            pe.parse_data_directories(directories=[
                DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
            for group in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
                for entry in getattr(pe, group, []):
                    if entry.dll.decode("ascii").lower() in UNREVIEWED_OPENSSL:
                        raise ValueError(f"Unaudited host OpenSSL required by {path}: {entry.dll!r}")
        finally:
            pe.close()


def strip_toc(entries):
    if any(Path(str(e[0]).replace("\\", "/")).name.lower() in UNREVIEWED_OPENSSL for e in entries):
        check_openssl_imports([entry[1] for entry in entries])
    return [entry for entry in entries if not excluded_name(entry[0])]


def strip_tree(root):
    files = [file for file in Path(root).rglob("*") if file.is_file()]
    if any(file.name.lower() in UNREVIEWED_OPENSSL for file in files):
        check_openssl_imports(files)
    for file in files:
        if excluded_name(file.name):
            print(f"Exclude system prerequisite or unaudited host duplicate: {file}")
            file.unlink()


def verify_helper(path):
    from PyInstaller.archive.readers import CArchiveReader
    bad = [name for name in CArchiveReader(str(path)).toc if excluded_name(name)]
    if bad:
        raise RuntimeError(f"Updater contains excluded system or host runtime: {bad}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("tree", type=Path)
    args = parser.parse_args()
    verify_helper(args.tree / "SECUpdateHelper.exe")
    strip_tree(args.tree)
