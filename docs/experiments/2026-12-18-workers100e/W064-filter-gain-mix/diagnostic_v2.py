from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, hashlib, json
import numpy as np
R=Path(__file__).resolve().parent
C=R.parent
sys.path.insert(0,str(C))
from common import *

def main():
    correction=read(R/'DIAGNOSTIC-PATH-CORRECTION-FREEZE.json')
    for p,h in correction['pins'].items():assert sha(p)==h,p
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    baseline=read(C/'BASELINE.json')
    H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w064_diagnostic_host')
    meta=read(C/'W060-mix-linearity/METADATA-PREFLIGHT.json')
    diagnostic=[]
    for pair in meta['pairs']:
        permanent=Path(pair['mix63_case']['input_f32'])
        assert sha(permanent)==pair['input_raw_sha256']
        for mix in [63,100]:
            c=pair[f'mix{mix}_case'];ref=Path(pair[f'reference{mix}'])
            assert c['input_f32_sha256']==pair['input_raw_sha256']
            assert sha(ref)==pair[f'reference{mix}_sha256']
            x=np.fromfile(permanent,dtype=np.float32).reshape((-1,2))
            r=np.fromfile(ref,dtype=np.float32).reshape((-1,2))
            windows=[dict(label=k,kind='original_named',bounds=v,quantity='stereo') for k,v in c['windows'].items()]
            cc=dict(name=c['name'],rate=c['rate'],bounds=c['bounds'],windows=windows,process_controls=c['actual_exposed_core_controls'])
            a,la=render(H.Core,Path(baseline['library']),cc,x)
            b,lb=render(H.Core,R/'libcandidate.dylib',cc,x)
            assert np.isfinite(a).all() and np.isfinite(b).all()
            old=score(a,r,cc);new=score(b,r,cc)
            exact=bool(np.array_equal(a.view(np.uint32),b.view(np.uint32)))
            if mix==100:assert exact
            diagnostic.append(dict(case=c['name'],mix=mix,rate=c['rate'],baseline=old,candidate=new,
                changes=compare(old,new,c['name']),candidate_baseline_bitexact=exact,
                baseline_raw_sha256=hashlib.sha256(a.tobytes()).hexdigest(),candidate_raw_sha256=hashlib.sha256(b.tobytes()).hexdigest(),
                baseline_latency=la,candidate_latency=lb))
            del x,r,a,b
    dump(R/'W060-DIAGNOSTIC.json',dict(complete=True,diagnostic_only=True,no_fit_or_alignment=True,cases=diagnostic,
        path_only_correction=True,new_reference_calls=0,candidate_audio_saved=0))
    for p,h in correction['pins'].items():assert sha(p)==h,p
    print('W064_DIAGNOSTIC_COMPLETE',len(diagnostic),flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
