"""Attach an exact CI installer to an already reviewed source-only draft."""
import argparse
from pathlib import Path
import re
from tools import publish_release as p

def stage(version, target, setup, alias):
    source_digest = p.require_redistribution_review(version)
    if not source_digest or not re.fullmatch("[0-9a-f]{40}", target):
        raise ValueError("Expected reviewed Studio release and exact commit")
    setup, alias = Path(setup), Path(alias)
    source = "SeirenEmoteController_Source_" + version + ".zip"
    expected = "SeirenEmoteController_Setup_" + version + ".exe"
    if setup.name != expected or alias.name != p.ALIAS or p.digest(setup) != p.digest(alias):
        raise ValueError("Installer name or alias mismatch")
    if not 1_000_000 <= setup.stat().st_size <= 300*1024*1024:
        raise ValueError("Invalid installer size")
    d = p.digest(setup)
    rs = p.releases()
    p.check_newer(rs, version)
    drafts = [r for r in rs if r["tag_name"] == "v" + version and r["draft"]]
    if len(drafts) != 1:
        raise ValueError("Expected exactly one staged source draft")
    rid = drafts[0]["id"]
    def validate(r):
        if r["tag_name"] != "v" + version or not r["draft"] or r["prerelease"] or r["target_commitish"] != target:
            raise ValueError("Draft metadata changed")
        a = p.assets(r)
        if set(a) - {source, expected, p.ALIAS} or source not in a:
            raise ValueError("Unexpected staged asset set")
        if p.require_digest(a[source]) != source_digest:
            raise ValueError("Reviewed source digest mismatch")
        for n in (expected, p.ALIAS):
            if n in a and p.require_digest(a[n]) != d:
                raise ValueError("Refusing to overwrite installer asset")
        return a
    for path in (setup, alias):
        a = validate(p.api("releases/" + str(rid)))
        if path.name not in a:
            p.gh("release", "upload", "v" + version, str(path), "--repo", p.REPO)
    p.check_release(p.api("releases/" + str(rid)), version, target, d)
    print("PASS: verified source draft and CI installer assets; still draft")

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("version")
    a.add_argument("target")
    a.add_argument("setup", type=Path)
    a.add_argument("alias", type=Path)
    n = a.parse_args()
    stage(n.version, n.target, n.setup, n.alias)
