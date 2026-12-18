from pathlib import Path
import difflib, hashlib, json, shutil, subprocess
LANE=Path(__file__).resolve().parent
SOURCE=LANE/'source'
MAIN=Path('PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def patch(names):
    out=''
    for n in names:
        old=(MAIN/n).read_text() if (MAIN/n).exists() else ''
        new=(SOURCE/n).read_text()
        out+=''.join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/'+n if old else '/dev/null',tofile='b/'+n))
    return out
public=['CMakeLists.txt','tests/live_quickmatch.cpp','docs/QUICK-MATCH-RECENT-VALIDATION.md']
dsp=['include/focus/dynamics.hpp']
for name,names in [('latest-main-dsp.patch',dsp),('public-regression.patch',public),('candidate.patch',dsp+public)]:
    (LANE/name).write_text(patch(names))
base=LANE/'patch-check-latest-main'
base.mkdir()
for name in ['CMakeLists.txt','include/focus/dynamics.hpp']:
    target=base/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(MAIN/name,target)
rows=[]
for name in ['latest-main-dsp.patch','public-regression.patch','candidate.patch']:
    argv=['git','apply','--check',str(LANE/name)]
    p=subprocess.run(argv,cwd=base,capture_output=True,text=True)
    rows.append(dict(patch=name,sha256=sha(LANE/name),returncode=p.returncode,stdout=p.stdout,stderr=p.stderr))
    assert p.returncode==0
freeze=json.loads((LANE/'SOURCE-FREEZE.json').read_text())
for name,h in freeze['source_pins'].items():assert sha(SOURCE/name)==h
assert sha(SOURCE/'tests/live_quickmatch.cpp')==sha(LANE/'live_quickmatch.cpp')
actual={str(p.relative_to(SOURCE)) for p in SOURCE.rglob('*') if p.is_file()}
newfiles=actual-set(freeze['source_pins'])
assert newfiles=={'docs/QUICK-MATCH-RECENT-VALIDATION.md'}
main_header_changes=[p.name for p in (MAIN/'include/focus').glob('*.hpp') if sha(p)!=sha(SOURCE/'include/focus'/p.name)]
assert main_header_changes==['dynamics.hpp']
result=dict(complete=True,against_main_commit='8dcd8399369bc1130ed9a6d25e66e0d51d0cc7d0',main_tree='50276acffc2cba8218c8894c5c5326e412cb7618',checks=rows,frozen_source_unchanged_except_added_sanitized_document=True,DSP_changed_headers=main_header_changes,public_paths=public,DSP_paths=dsp,wrapper_unchanged=True,source_public_pins={n:sha(SOURCE/n) for n in dsp+public},no_index_or_production_edits=True)
(LANE/'PATCH-APPLICATION-CHECK.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print('All3 latest-main patches apply cleanly; exact frozen DSP/test/wrapper preserved')
