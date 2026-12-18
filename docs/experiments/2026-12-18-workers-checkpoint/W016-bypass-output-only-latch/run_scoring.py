from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import *
import ast
import subprocess

R = Path(__file__).resolve().parent
ast.parse(Path(__file__).read_text())
for n in ['ENGINEERING-RESULT.json','COMPATIBILITY-RESULT.json']:
    assert read(R/n)['pass_gate'], n
dump(R/'SCORER-PREREQUISITES-FREEZE.json',dict(complete=True,before_first_canonical_output=True,
    runner_sha256=sha(__file__),oracle_pass=read(R/'ORACLE-RESULT.json')['pass_gate'],
    pins={str(R/n):sha(R/n) for n in ['ORACLE-RESULT.json','ENGINEERING-RESULT.json','COMPATIBILITY-RESULT.json','SCORER-PLAN.json']},
    conditional='Always all default19; full248 onlyafteroracle usefulgate and unchanged sharedSCORER default19 gates.'))
if read(R/'ORACLE-RESULT.json')['pass_gate']:
    result=subprocess.run([sys.executable,str(R.parent/'SCORER.py'),'--plan',str(R/'SCORER-PLAN.json')],capture_output=True,text=True,timeout=1800)
    (R/'scorer.stdout').write_text(result.stdout);(R/'scorer.stderr').write_text(result.stderr)
    assert result.returncode==0,result.stderr
else:
    baseline=read(R.parent/'BASELINE.json');out=R/'currentmain-panel-only';out.mkdir()
    H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w016_panel')
    rows={};strict=[];material=[];clips=[]
    cases={c['name']:c for c in baseline['cases']}
    for name in baseline['default_panel']:
        c=cases[name]
        for k in ['input','reference']:assert sha(c[k])==c[k+'_sha256']
        x=np.load(c['input'],allow_pickle=False);r=np.load(c['reference'],allow_pickle=False)
        y,lat=render(H.Core,R/'libcandidate.dylib',c,x);assert np.isfinite(y).all()
        s=score(y,r,c);checks=compare(c['baseline'],s,name)
        strict+=checks['strict_losses'];material+=checks['material_regressions'];clips+=checks['clipping_count_increases']
        row=dict(case=name,baseline=c['baseline'],candidate=s,checks=checks,latency_readbacks=lat,
            output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),all_candidate_audio_discarded=True)
        rows[name]=row;dump(out/(name+'.json'),row);del x,r,y
    mm=means(rows,baseline['default_panel'])
    dump(out/'RESULT.json',dict(complete=True,coverage=dict(full=len(rows)),full248_evaluated=False,
        development_eligible=False,panel_means=mm,strict_losses=strict,material_regressions=material,
        clipping_count_increases=clips,panel_regression_gates_pass=not(strict or material or clips) and means_pass(mm),
        conditional_full248_blocked_by_oracle_gate=True))
