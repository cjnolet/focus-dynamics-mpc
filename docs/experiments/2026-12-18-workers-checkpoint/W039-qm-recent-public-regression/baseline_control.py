from pathlib import Path
import datetime, hashlib, json, subprocess
LANE=Path(__file__).resolve().parent
MAIN=Path('PRIVATE-WORKTREES/focus-quickmatch-notifications/focus-dynamics-mpc')
SYSROOT='SDKROOT'
commands=[['/usr/bin/clang++','-std=c++17','-O3','-isysroot',SYSROOT,'-isystem',SYSROOT+'/usr/include/c++/v1','-I'+str(MAIN/'include'),str(LANE/'live_quickmatch.cpp'),'-o',str(LANE/'baseline-public-control')],[str(LANE/'baseline-public-control')]]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
(LANE/'BASELINE-CONTROL-PLAN.json').write_text(json.dumps(dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),purpose='Negative regression control: unchanged current-main core must fail the already frozen public past-EMA gate. Not a new model or selection; no rerun of candidate.',script_sha256=sha(Path(__file__)),test_sha256=sha(LANE/'live_quickmatch.cpp'),baseline_headers={p.name:sha(p) for p in (MAIN/'include/focus').glob('*.hpp')},commands=commands,expected_failure='Quick Match regression: constant-selected-Output past EMA exceeds .1 dB'),indent=2)+'\n')
rows=[]
for i,args in enumerate(commands):
    p=subprocess.run(args,capture_output=True,text=True)
    (LANE/f'baseline-control-{i}.stdout').write_text(p.stdout)
    (LANE/f'baseline-control-{i}.stderr').write_text(p.stderr)
    rows.append(dict(argv=args,returncode=p.returncode))
    if i==0: assert p.returncode==0
    else: assert p.returncode==1 and p.stderr.strip()=='Quick Match regression: constant-selected-Output past EMA exceeds .1 dB'
(LANE/'BASELINE-CONTROL-RESULT.json').write_text(json.dumps(dict(complete=True,expected_old_core_failure_observed=True,rows=rows),indent=2)+'\n')
print('Unchanged current-main fails frozen recent-level test as expected')
