from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, ctypes, hashlib, json, shutil, subprocess
import numpy as np
R = Path(__file__).resolve().parent
C = R.parent
sys.path.insert(0, str(C))
from common import *
import SCORER

def main():
    plan = read(R / 'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():
        assert sha(p)==h,p
    assert shutil.disk_usage(R).free >= 4*1024**3
    q = subprocess.run([str(R/'minimal')], capture_output=True, text=True)
    (R/'minimal.stdout').write_text(q.stdout);(R/'minimal.stderr').write_text(q.stderr)
    assert q.returncode==0,q.stdout+q.stderr
    engineering=json.loads(q.stdout);assert engineering['all_pass']
    dump(R/'MINIMAL-ENGINEERING.json',engineering)
    baseline=read(C/'BASELINE.json');by={c['name']:c for c in baseline['cases']}
    H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w064_host')
    # No baseline sample files are generated. Existing cache is verified casewise.
    verified=[];fullwet=[]
    for name in plan['panel']:
        c=by[name]
        for key in ['input','reference','baseline_output']:
            assert sha(c[key])==c[key+'_sha256']
        x=np.load(c['input'],allow_pickle=False);r=np.load(c['reference'],allow_pickle=False)
        saved=np.load(c['baseline_output'],allow_pickle=False)
        y,lat=render(H.Core,Path(baseline['library']),c,x)
        assert np.array_equal(y.view(np.uint32),saved.view(np.uint32)),name
        assert score(y,r,c)==c['baseline'],name
        verified.append(dict(case=name,bitexact=True,scalar_metadata_exact=True))
        if all(p.get('mix',100.)==100. and not p.get('bypass',False) for p in c['process_controls']):
            z,_=render(H.Core,R/'libcandidate.dylib',c,x)
            assert np.array_equal(z.view(np.uint32),saved.view(np.uint32)),name
            fullwet.append(dict(case=name,channel_samples=int(z.size),bitexact=True))
            del z
        del x,r,saved,y
    synthetic=[]
    for rate in [8000,44100,48000,88200,96000,192000]:
        n=np.arange(4096);x=np.stack([.125*np.sin(2*np.pi*997*n/rate),.19*np.cos(2*np.pi*301*n/rate)],axis=1).astype(np.float32)
        controls=[dict(threshold=-42.,output=17.,speed=1.,knee='Hard ',auto_gain='Auto '),
                  dict(threshold=-12.,output=-30.,speed=337.7,knee='Soft ',priority=18.,tilt=-12.),
                  dict(threshold=-48.,output=24.,speed=1.25,knee='Hard ',priority=-18.,tilt=12.,priority_type='Hi-Shelf ',priority_freq=20000.),
                  dict(threshold=0.,output=0.,speed=10.,knee='Soft ',auto_gain='Manual ')]
        c=dict(rate=rate,bounds=[0,1024,2048,3072,4096],process_controls=controls)
        a,_=render(H.Core,Path(baseline['library']),c,x);b,_=render(H.Core,R/'libcandidate.dylib',c,x)
        assert np.array_equal(a.view(np.uint32),b.view(np.uint32)),rate
        synthetic.append(dict(rate=rate,channel_samples=int(a.size),bitexact=True))
        del x,a,b
    dump(R/'BASELINE-AND-FULLWET-IDENTITY.json',dict(complete=True,all_pass=True,
        baseline_verified=verified,fullwet_panel=fullwet,fullwet_synthetic=synthetic,
        q2_included=any(v['case']=='speed-dev-soft-combined-r96000-q2p0' for v in fullwet),candidate_audio_saved=0))
    SCORER.execute(R/'PLAN-FREEZE.json')
    # Optional direct-reference mechanism diagnostic, predeclared and never a gate waiver.
    meta=read(C/'W060-mix-linearity/METADATA-PREFLIGHT.json')
    pairs=meta['pairs']
    diagnostic=[]
    for pair in pairs:
        for mix in [63,100]:
            c=pair[f'mix{mix}_case'];ref=Path(pair[f'reference{mix}'])
            assert sha(ref)==pair[f'reference{mix}_sha256']
            x=np.fromfile(c['input_f32'],dtype=np.float32).reshape((-1,2))
            assert hashlib.sha256(x.tobytes()).hexdigest()==pair['input_raw_sha256']
            r=np.fromfile(ref,dtype=np.float32).reshape((-1,2))
            windows=[dict(label=k,kind='original_named',bounds=v,quantity='stereo') for k,v in c['windows'].items()]
            cc=dict(name=c['name'],rate=c['rate'],bounds=c['bounds'],windows=windows,process_controls=c['actual_exposed_core_controls'])
            a,_=render(H.Core,Path(baseline['library']),cc,x);b,_=render(H.Core,R/'libcandidate.dylib',cc,x)
            old=score(a,r,cc);new=score(b,r,cc)
            exact=bool(np.array_equal(a.view(np.uint32),b.view(np.uint32)))
            if mix==100:assert exact
            diagnostic.append(dict(case=c['name'],mix=mix,rate=c['rate'],baseline=old,candidate=new,
                changes=compare(old,new,c['name']),candidate_baseline_bitexact=exact,
                baseline_raw_sha256=hashlib.sha256(a.tobytes()).hexdigest(),candidate_raw_sha256=hashlib.sha256(b.tobytes()).hexdigest()))
            del x,r,a,b
    dump(R/'W060-DIAGNOSTIC.json',dict(complete=True,diagnostic_only=True,no_fit_or_alignment=True,cases=diagnostic,
        new_reference_calls=0,candidate_audio_saved=0))
    for p,h in plan['pins'].items():assert sha(p)==h,p
    print('W064_COMPLETED',flush=True)

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
