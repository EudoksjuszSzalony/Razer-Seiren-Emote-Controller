"""Fail closed when the stable 2.0.0 native payload differs from the audited build."""
import json
from pathlib import Path
import sys

GENERATED = {"SeirenEmoteController.exe", "SECUpdateHelper.exe"}
PIN = Path(__file__).with_name("SEC2_RELEASE_PAYLOAD.json")

def verify(inventory, expected):
    items = inventory["packaged_binaries"]
    actual = {item["path"]: item["sha256"] for item in items}
    if len(actual) != len(items) or not GENERATED <= actual.keys():
        raise ValueError("Incomplete or duplicate packaged native inventory")
    for name in GENERATED:
        del actual[name]
    extra = sorted(actual.keys() - expected.keys())
    missing = sorted(expected.keys() - actual.keys())
    changed = sorted(name for name in actual.keys() & expected.keys() if actual[name] != expected[name])
    if extra or missing or changed:
        raise ValueError(f"Native payload differs from audit: extra={extra}, missing={missing}, changed={changed}")
    return len(actual)

if __name__ == "__main__":
    print("PASS: exact audited non-generated native binaries:", verify(
        json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")),
        json.loads(PIN.read_text(encoding="utf-8"))))
