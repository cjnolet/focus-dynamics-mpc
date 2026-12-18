from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,json,subprocess
R=Path(__file__).resolve().parent
C=R.parent
sys.path.insert(0,str(C))
from common import *
import SCORER

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    q=subprocess.run([str(R/'minimal')],capture_output=True,text=True)
    (R/'minimal.stdout').write_text(q.stdout)
    (R/'minimal.stderr').write_text(q.stderr)
    engineering=json.loads(q.stdout)
    dump(R/'MINIMAL-ENGINEERING.json',engineering)
    assert q.returncode==0 and engineering['all_pass'],engineering
    baseline=read(C/'BASELINE.json');by={c['name']:c for c in baseline['cases']}
    H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w051_baseline_host')
    verified=[]
    for name in plan['panel']:
        c=by[name]
        for key in ['input','reference','baseline_output']:assert sha(c[key])==c[key+'_sha256']
        x=np.load(c['input'],allow_pickle=False);r=np.load(c['reference'],allow_pickle=False);saved=np.load(c['baseline_output'],allow_pickle=False)
        y,lat=render(H.Core,Path(baseline['library']),c,x)
        assert np.array_equal(y.view(np.uint32),saved.view(np.uint32)),name
        assert score(y,r,c)==c['baseline'],name
        verified.append(dict(case=name,bitexact=True,scalars_exact=True,latency_readbacks=lat))
        del x,r,saved,y
    dump(R/'BASELINE-IDENTITY.json',dict(complete=True,all_pass=True,cases=verified,candidate_outputs_not_yet_rendered=True))
    SCORER.execute(R/'PLAN-FREEZE.json')

if __name__=='__main__':
    ast.parse(Path(__file__).read_text());main()
