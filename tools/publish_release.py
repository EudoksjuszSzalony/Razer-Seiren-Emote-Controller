"""Release-only GitHub orchestration. Never execute downloaded installers."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

REPO = 'EudoksjuszSzalony/Razer-Seiren-Emote-Controller'
ROOT = Path(__file__).resolve().parents[1]
ALIAS = 'SeirenEmoteController_Setup_Latest.exe'
MANIFEST = 'sec-update.json'
SIGNATURE = 'sec-update.sig'


def version(v):
    if not re.fullmatch(r'(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})\.(0|[1-9]\d{0,5})', v):
        raise ValueError('Invalid stable version')
    return tuple(map(int, v.split('.')))


def require_redistribution_review(v):
    """Fail closed for Studio until release-specific source and notices are reviewed."""
    if version(v)[0] < 2:
        return
    gate = json.loads((ROOT / ("docs/RELEASE_" + v + "_GATE.json")).read_text(encoding="utf-8"))
    required = {"version": v, "redistribution_review": "approved",
                "corresponding_source": "verified", "source_asset_verification": "verified"}
    source_digest = gate.pop("source_bundle_sha256", "")
    if gate != required or not re.fullmatch(r"sha256:[0-9a-f]{64}", source_digest):
        raise ValueError("Studio redistribution/source release gate is not complete")
    return source_digest


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True)


def api(path):
    return json.loads(gh('api', 'repos/'+REPO+'/'+path))


def releases():
    return [r for page in json.loads(gh('api', '--paginate', '--slurp', 'repos/'+REPO+'/releases?per_page=100')) for r in page]


def digest(path):
    with path.open('rb') as f:
        return 'sha256:'+hashlib.file_digest(f, 'sha256').hexdigest()


def assets(release):
    result = {}
    for a in release['assets']:
        if a['name'] in result:
            raise ValueError('Duplicate release asset')
        result[a['name']] = a
    return result


def require_digest(a):
    d = a.get('digest') or ''
    if a.get('state') != 'uploaded' or not re.fullmatch(r'sha256:[0-9a-f]{64}', d):
        raise ValueError('Missing uploaded asset digest')
    return d


def check_release(r, v, target, expected=None):
    if r['tag_name'] != 'v'+v or r['draft'] is not True or r['prerelease'] is not False or r['target_commitish'] != target:
        raise ValueError('Release is not the expected stable draft')
    a = assets(r)
    setup = 'SeirenEmoteController_Setup_'+v+'.exe'
    allowed = {setup, ALIAS, MANIFEST, SIGNATURE}
    required = {setup, ALIAS}
    if version(v)[0] >= 2:
        source_name = 'SeirenEmoteController_Source_'+v+'.zip'
        source_digest = require_redistribution_review(v)
        allowed.add(source_name)
        required.add(source_name)
        if source_name not in a or require_digest(a[source_name]) != source_digest:
            raise ValueError('Missing or mismatched reviewed source bundle')
    if set(a)-allowed or not required <= set(a):
        raise ValueError('Unexpected release asset set')
    d = require_digest(a[setup])
    if require_digest(a[ALIAS]) != d or (expected is not None and d != expected):
        raise ValueError('Installer or alias digest mismatch')
    if not 1_000_000 <= a[setup]['size'] <= 300*1024*1024 or a[ALIAS]['size'] != a[setup]['size']:
        raise ValueError('Invalid installer size')
    return d


def check_newer(rs, v):
    for r in rs:
        if not r['draft'] and not r['prerelease'] and r['tag_name'].startswith('v'):
            try:
                other = version(r['tag_name'][1:])
            except ValueError:
                continue
            if other >= version(v):
                raise ValueError('A matching or newer stable release is already published')


def prepare():
    v = (ROOT/'VERSION').read_text(encoding='ascii').strip()
    version(v)
    rs = releases()
    drafts = [r for r in rs if r['tag_name'] == 'v'+v and r['draft']]
    if not drafts:
        print('No matching draft to publish.')
        return
    if len(drafts) != 1:
        raise ValueError('Ambiguous draft')
    require_redistribution_review(v)
    r = drafts[0]
    target = r['target_commitish']
    trigger = os.environ.get('BUILD_HEAD', '')
    if trigger and target != trigger:
        print('Draft belongs to an earlier build; use manual dispatch if needed.')
        return
    check_newer(rs, v)
    if not re.fullmatch('[0-9a-f]{40}', target):
        raise ValueError('Draft must target an exact commit')
    subprocess.run(['git', 'merge-base', '--is-ancestor', target, 'HEAD'], cwd=ROOT, check=True)
    if version(v)[0] >= 2:
        target_gate = subprocess.check_output(['git', 'show', target+':docs/RELEASE_'+v+'_GATE.json'], cwd=ROOT, text=True)
        if json.loads(target_gate) != json.loads((ROOT / ('docs/RELEASE_'+v+'_GATE.json')).read_text(encoding='utf-8')):
            raise ValueError('Draft source review differs from release checkout')
    source_version = subprocess.check_output(['git', 'show', target+':VERSION'], cwd=ROOT, text=True).strip()
    if source_version != v:
        raise ValueError('Draft source version mismatch')
    tag_ref = 'refs/tags/v'+v
    if subprocess.run(['git','show-ref','--verify','--quiet',tag_ref],cwd=ROOT).returncode == 0:
        if subprocess.check_output(['git','rev-parse',tag_ref+'^{commit}'],cwd=ROOT,text=True).strip() != target:
            raise ValueError('Existing tag points to another commit')
    d = check_release(r, v, target)
    events = ('push', 'workflow_dispatch') if version(v)[0] >= 2 else ('push',)
    runs = [x for event in events for x in api('actions/workflows/windows-installer.yml/runs?head_sha='+target+'&branch=main&event='+event+'&status=success&per_page=100')['workflow_runs']]
    runs = [x for x in runs if x['head_sha']==target and x['head_branch']=='main' and x['event'] in events and x['conclusion']=='success']
    runs.sort(key=lambda x: x['id'], reverse=True)
    if not runs:
        raise ValueError('No successful main installer build for draft commit')
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
        for k, val in {'ready':'true','version':v,'release_id':r['id'],'target':target,'digest':d,'run_id':runs[0]['id']}.items():
            f.write(f'{k}={val}\n')
    print('Verified draft metadata and successful Windows build for v'+v)


def context():
    v = os.environ['RELEASE_VERSION']
    version(v)
    rid = os.environ['RELEASE_ID']
    target = os.environ['RELEASE_TARGET']
    d = os.environ['RELEASE_DIGEST']
    run = os.environ['BUILD_RUN_ID']
    if not rid.isdecimal() or not run.isdecimal() or not re.fullmatch('[0-9a-f]{40}',target) or not re.fullmatch('sha256:[0-9a-f]{64}',d):
        raise ValueError('Invalid release context')
    if (ROOT/'VERSION').read_text(encoding='ascii').strip() != v:
        raise ValueError('Signing checkout version mismatch')
    return v, rid, target, d, run


def download(stage):
    v,rid,target,d,run = context()
    check_newer(releases(),v)
    check_release(api('releases/'+rid),v,target,d)
    name = 'SeirenEmoteController_Setup_'+v+'.exe'
    stage.mkdir(parents=True,exist_ok=False)
    build = stage/'build'
    draft = stage/'draft'
    gh('run','download',run,'--repo',REPO,'--name','SeirenEmoteController-Setup-Windows-x64','--dir',str(build))
    gh('release','download','v'+v,'--repo',REPO,'--pattern',name,'--dir',str(draft))
    if digest(build/name) != d or digest(draft/name) != d:
        raise ValueError('Draft installer differs from successful CI artifact')
    if version(v)[0] >= 2:
        source_name = 'SeirenEmoteController_Source_'+v+'.zip'
        gh('release','download','v'+v,'--repo',REPO,'--pattern',source_name,'--dir',str(draft))
        if digest(draft/source_name) != require_redistribution_review(v):
            raise ValueError('Downloaded source bundle differs from reviewed digest')
    print('PASS: exact draft installer matches CI artifact')


def publish(stage):
    sys.path.insert(0,str(ROOT))
    import sec_update as u
    v,rid,target,d,_ = context()
    require_redistribution_review(v)
    draft = stage/'draft'
    if version(v)[0] >= 2 and digest(draft/('SeirenEmoteController_Source_'+v+'.zip')) != require_redistribution_review(v):
        raise ValueError('Source bundle changed after verification')
    name = 'SeirenEmoteController_Setup_'+v+'.exe'
    m = u.validate_manifest((draft/MANIFEST).read_bytes(),(draft/SIGNATURE).read_bytes(),'0.0.0',expected=v)
    u.verify_file(draft/name,m)
    if digest(draft/name) != d:
        raise ValueError('Installer changed after signing')
    check_newer(releases(),v)
    r = api('releases/'+rid)
    check_release(r,v,target,d)
    for n in (MANIFEST,SIGNATURE):
        a = assets(r).get(n)
        if a is None:
            gh('release','upload','v'+v,str(draft/n),'--repo',REPO)
        elif require_digest(a) != digest(draft/n):
            raise ValueError('Existing signature asset differs; refusing overwrite')
    r = api('releases/'+rid)
    check_release(r,v,target,d)
    a = assets(r)
    for n in (MANIFEST,SIGNATURE):
        if require_digest(a[n]) != digest(draft/n):
            raise ValueError('Remote signature digest mismatch')
    check_newer(releases(),v)
    gh('release','edit','v'+v,'--repo',REPO,'--draft=false','--latest')
    r = api('releases/'+rid)
    if r['draft'] or r['prerelease'] or r['tag_name'] != 'v'+v:
        raise ValueError('Publication not confirmed')
    print('PASS: published signed stable release v'+v)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'prepare':
        prepare()
    elif cmd == 'download':
        download(Path(sys.argv[2]))
    elif cmd == 'publish':
        publish(Path(sys.argv[2]))
    else:
        raise SystemExit('Unknown release command')
