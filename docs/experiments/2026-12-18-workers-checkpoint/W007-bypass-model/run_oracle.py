from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import *
import ast, subprocess, shutil
R=Path(__file__).resolve().parent;O=R.parent/'oracle01-bypass'
assert shutil.disk_usage(R).free>=4*1024**3
builds=read(R/'CANDIDATE-BUILDS.json');freeze=read(R/'CANDIDATE-FREEZE.json')
for p,h in freeze['source_pins'].items():assert sha(p)==h,p
for n,h in builds['artifacts'].items():assert sha(R/n)==h,n
H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w007core')
payload=read(O/'reference/capture-plan.json');old={c['name']:c for c in read(O/'RESULTS.json')['cases']}
def run(rate):
    out=R/f'oracle-r{rate:06d}';out.mkdir()
    rows={};strict=[];material=[];clips=[]
    for c in payload['cases']:
        if c['rate']!=rate:continue
        x=np.load(c['input'],allow_pickle=False);raw=O/'reference'/(c['name']+'-reference.f32')
        r=np.fromfile(raw,np.float32).reshape(-1,2)
        cc=dict(c,process_controls=c['actual_exposed_core_controls'],windows=[dict(kind='original_named',label=k,bounds=v,quantity='stereo') for k,v in c['windows'].items()])
        y,lat=render(H.Core,R/'libcandidate.dylib',cc,x)
        assert np.isfinite(y).all()
        s=score(y,r,cc);checks=compare(old[c['name']]['currentmain'],s,c['name'])
        strict+=checks['strict_losses'];material+=checks['material_regressions'];clips+=checks['clipping_count_increases']
        blocks=[]
        for block in [1,37]:
            other,_=render(H.Core,R/'libcandidate.dylib',cc,x,block)
            assert np.array_equal(y.view(np.uint32),other.view(np.uint32)),(c['name'],block)
            blocks.append(dict(block=block,bitexact=True))
        row=dict(name=c['name'],baseline=old[c['name']]['currentmain'],candidate=s,checks=checks,blocks=blocks,latency=lat,
            reference_raw_sha256=sha(raw),output_raw_sha256=hashlib.sha256(y.tobytes()).hexdigest(),reference_mid_peak=float(np.max(abs(.5*(r[:,0].astype(float)+r[:,1].astype(float))))),candidate_audio_saved=False)
        rows[c['name']]=row;dump(out/(c['name']+'.json'),row)
        del x,r,y
    mm=means(rows,list(rows));target=all(mm['candidate'][k]<=.1*mm['baseline'][k] for k in ['absolute_rms','relative_rms'])
    passed=target and not(strict or material or clips) and means_pass(mm)
    result=dict(complete=True,rate=rate,cases=len(rows),means=mm,target90percent=bool(target),strict_losses=strict,material_regressions=material,clip_count_increases=clips,pass_gate=bool(passed),rows={n:dict(path=str(out/(n+'.json')),sha256=sha(out/(n+'.json'))) for n in rows})
    dump(out/'RESULT.json',result);print(rate,passed,mm,flush=True)
    return passed

dump(R/'ORACLE-EXECUTION-FREEZE.json',dict(complete=True,before_first_candidate_output=True,runner_sha256=sha(__file__),candidate_freeze_sha256=sha(R/'CANDIDATE-FREEZE.json'),library_sha256=sha(R/'libcandidate.dylib'),partition='48k first;96k only if all48k gatespass'))
passed=run(48000)
if passed:passed=run(96000)
dump(R/'ORACLE-RESULT.json',dict(complete=True,all_train_reserved_pass=bool(passed),new_reference_calls=0,candidate_audio_arrays_saved=0))
