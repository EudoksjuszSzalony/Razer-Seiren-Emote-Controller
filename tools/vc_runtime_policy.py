"""Exclude Microsoft VC runtime files from SEC's Windows release payload."""
from pathlib import Path
import re

VC_RUNTIME = re.compile(
    r"^(?:msvcp|vcruntime|vccorlib|concrt|vcomp|msvcr|vcamp)\d[^/\\]*\.dll$",
    re.IGNORECASE,
)


def is_vc_runtime(path):
    return bool(VC_RUNTIME.fullmatch(str(path).replace("\\", "/").rsplit("/", 1)[-1]))


def strip_toc(entries):
    return [entry for entry in entries if not is_vc_runtime(entry[0])]


def strip_tree(root):
    for file in Path(root).rglob("*"):
        if file.is_file() and is_vc_runtime(file.name):
            print(f"Exclude system prerequisite: {file}")
            file.unlink()


def verify_helper(path):
    from PyInstaller.archive.readers import CArchiveReader
    bad = [name for name in CArchiveReader(str(path)).toc if is_vc_runtime(name)]
    if bad:
        raise RuntimeError(f"Updater contains VC runtime: {bad}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("tree", type=Path)
    args = parser.parse_args()
    verify_helper(args.tree / "SECUpdateHelper.exe")
    strip_tree(args.tree)
