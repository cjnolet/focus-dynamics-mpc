from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, hashlib, json, shutil, subprocess
R = Path(__file__).resolve().parent
C = R.parent
sys.path.insert(0, str(C))
from common import *
import SCORER

def main():
    plan = read(R / 'PLAN-FREEZE.json')
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    result = subprocess.run([str(R / 'minimal')], capture_output=True, text=True)
    (R / 'minimal.stdout').write_text(result.stdout)
    (R / 'minimal.stderr').write_text(result.stderr)
    minimal = json.loads(result.stdout)
    dump(R / 'MINIMAL-ENGINEERING.json', minimal)
    assert result.returncode == 0 and minimal['all_pass'], minimal
    baseline = read(C / 'BASELINE.json')
    by = {c['name']: c for c in baseline['cases']}
    H = module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'), '_w065_host')
    lib = Path(plan['library'])
    # Synthetic engineering is deterministic and not a reference/audio corpus.
    engineering=[]
    for rate in [8000,44100,48000,88200,96000,192000]:
        t=np.arange(4096,dtype=np.float64)/rate
        x=np.column_stack([.21*np.sin(2*np.pi*997*t),.19*np.cos(2*np.pi*619*t)]).astype(np.float32)
        base=dict(bypass=False,threshold=-42.,auto_gain='Manual ',output=-18.,speed=1.,knee='Hard ',priority=0.,tilt=0.,mix=100.,priority_freq=1000.,priority_type='Bell ',priority_on_off='Off ')
        for auto in ['Manual ','Auto ']:
            for knee in ['Hard ','Soft ']:
                p=base | dict(auto_gain=auto,knee=knee)
                c=dict(rate=rate,bounds=[0,len(x)],process_controls=[p])
                old,_=render(H.Core,Path(baseline['library']),c,x)
                new,_=render(H.Core,lib,c,x)
                assert np.array_equal(old.view(np.uint32),new.view(np.uint32)),('fullwet',rate,auto,knee)
                engineering.append(dict(kind='fullwet_bitexact',rate=rate,auto=auto,knee=knee,channel_samples=int(new.size)))
                del old,new
        c=dict(rate=rate,bounds=[0,701,1703,2789,len(x)],process_controls=[
            base | dict(mix=63.),base | dict(mix=0.,auto_gain='Auto ',knee='Soft '),
            base | dict(mix=37.,auto_gain='Auto ',output=12.),base | dict(mix=100.,bypass=True)])
        expected,_=render(H.Core,lib,c,x,128)
        for block in [1,37]:
            actual,_=render(H.Core,lib,c,x,block)
            assert np.array_equal(actual.view(np.uint32),expected.view(np.uint32)),('block',rate,block)
            engineering.append(dict(kind='block_bitexact',rate=rate,block=block,channel_samples=int(actual.size)))
            del actual
        with H.Core(lib,rate) as h:
            for p in c['process_controls']:h.process(x[:128],p)
            h.lib.focus_core_reset.argtypes=[H.ctypes.c_void_p]
            h.lib.focus_core_reset.restype=None
            h.lib.focus_core_reset(h.handle)
            after=h.process(x,base | dict(mix=63.))
        with H.Core(lib,rate) as h:
            fresh=h.process(x,base | dict(mix=63.))
        assert np.array_equal(after.view(np.uint32),fresh.view(np.uint32)),('reset',rate)
        engineering.append(dict(kind='reset_bitexact',rate=rate,channel_samples=int(after.size)))
        del x,expected,after,fresh
    dump(R / 'PARTITION-RESET-FULLWET.json',dict(complete=True,all_pass=True,checks=engineering,candidate_audio_arrays_saved=0))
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
        verified.append(dict(case=name,bitexact=True,all_scalar_metadata_exact=True,records=len(c['baseline']['records'])))
        if all(float(p['mix'])==100. and not p['bypass'] for p in c['process_controls']):
            candidate,_=render(H.Core,lib,c,x)
            assert np.array_equal(candidate.view(np.uint32),saved.view(np.uint32)),('fullwet_canonical',name)
            fullwet.append(dict(case=name,bitexact=True,channel_samples=int(candidate.size),raw_sha256=hashlib.sha256(candidate.tobytes()).hexdigest()))
            del candidate
        del x,r,saved,y
    dump(R / 'BASELINE-IDENTITY.json',dict(complete=True,all_pass=True,cases=verified))
    dump(R / 'FULLWET-CANONICAL.json',dict(complete=True,all_pass=True,cases=fullwet,includes_q2=any('q2p0' in c['case'] for c in fullwet)))
    SCORER.execute(R / 'PLAN-FREEZE.json')

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
