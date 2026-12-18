from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast, ctypes, json, shutil, subprocess
import numpy as np
R=Path(__file__).resolve().parent
C=R.parent
sys.path.insert(0,str(C))
from common import *
import SCORER

def partition(Core, library, rate, x, controls, bounds, sizes):
    pieces=[]
    with Core(library,rate) as h:
        index=0
        for a,z,p in zip(bounds,bounds[1:],controls):
            at=a
            while at<z:
                end=min(z,at+sizes[index%len(sizes)])
                pieces.append(h.process(x[at:end],p))
                at=end;index+=1
        assert h.latency==0
    return np.concatenate(pieces)

def engineering(Core, old, new):
    static=[];blocks=[];resets=[];tilt=[]
    for rate in [8000,44100,48000,88200,96000,192000]:
        n=np.arange(4096,dtype=np.float64)
        x=np.stack([.21*np.sin(2*np.pi*997*n/rate)+.03*np.cos(2*np.pi*109*n/rate),.13*np.sin(2*np.pi*1543*n/rate+.17)],axis=1).astype(np.float32)
        p=dict(threshold=-30.,auto_gain='Manual ',output=0.,speed=10.,priority=7.,tilt=-2.,priority_freq=710.,priority_on_off='On ',mix=100.)
        for shape in ['Bell ','Lo-Shelf ','Hi-Shelf ']:
            for knee in ['Hard ','Soft ']:
                q=p|dict(priority_type=shape,knee=knee)
                a=partition(Core,old,rate,x,[q],[0,len(x)],[128])
                b=partition(Core,new,rate,x,[q],[0,len(x)],[128])
                assert np.array_equal(a.view(np.uint32),b.view(np.uint32)),(rate,shape,knee)
                static.append(dict(rate=rate,shape=shape.strip(),knee=knee.strip(),bitexact=True,channel_samples=int(a.size)))
                del a,b
        # Tilt-only automation must be exactly the original instantaneous path.
        for shape in ['Bell ','Lo-Shelf ','Hi-Shelf ']:
            q=p|dict(knee='Hard ',priority_type=shape)
            controls=[q|dict(tilt=v) for v in [-2.,4.,-12.,12.,0.]]
            bounds=[0,37,513,1487,3072,4096]
            a=partition(Core,old,rate,x,controls,bounds,[128])
            b=partition(Core,new,rate,x,controls,bounds,[128])
            assert np.array_equal(a.view(np.uint32),b.view(np.uint32)),('tilt-only',rate,shape)
            tilt.append(dict(rate=rate,shape=shape.strip(),bitexact=True,channel_samples=int(a.size)))
            del a,b
        p=p|dict(knee='Hard ',priority_type='Bell ')
        controls=[p,p|dict(priority=-13.,tilt=8.,priority_freq=5700.,priority_type='Hi-Shelf '),p|dict(priority=-12.7),p|dict(priority_on_off='Off ',tilt=0.),p|dict(priority=11.,tilt=5.)]
        bounds=[0,37,513,1487,3072,4096]
        expected=partition(Core,new,rate,x,controls,bounds,[128])
        for sizes in [[1],[37],[3,17,512,1,128]]:
            actual=partition(Core,new,rate,x,controls,bounds,sizes)
            assert np.array_equal(actual.view(np.uint32),expected.view(np.uint32)),(rate,sizes)
            blocks.append(dict(rate=rate,partition=sizes,bitexact=True));del actual
        with Core(new,rate) as h:
            h.lib.focus_core_reset.argtypes=[ctypes.c_void_p]
            h.lib.focus_core_reset.restype=None
            for cycle in range(2):
                h.process(x[:389],controls[1])
                h.lib.focus_core_reset(h.handle)
                pieces=[]
                for a,z,q in zip(bounds,bounds[1:],controls):
                    for at in range(a,z,128):
                        pieces.append(h.process(x[at:min(at+128,z)],q))
                actual=np.concatenate(pieces)
                assert np.array_equal(actual.view(np.uint32),expected.view(np.uint32)),(rate,cycle)
                resets.append(dict(rate=rate,cycle=cycle,bitexact=True));del pieces,actual
        assert np.isfinite(expected).all()
        del expected,x
    return dict(complete=True,all_pass=True,static_identity_cases=len(static),tilt_only_identity_cases=len(tilt),tilt_only=tilt,partition_cases=len(blocks),reset_cases=len(resets),static=static,blocks=blocks,resets=resets,candidate_audio_saved=0)

def main():
    assert shutil.disk_usage(R).free>=4*1024**3
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():
        assert sha(p)==h,p
    p=subprocess.run([str(R/'minimal')],capture_output=True,text=True)
    (R/'minimal.stdout').write_text(p.stdout)
    (R/'minimal.stderr').write_text(p.stderr)
    minimal=json.loads(p.stdout)
    dump(R/'MINIMAL-ENGINEERING.json',minimal)
    assert p.returncode==0 and minimal['all_pass'],p.stdout+p.stderr
    base=read(C/'BASELINE.json');by={c['name']:c for c in base['cases']}
    H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w084_host')
    dump(R/'STATIC-BLOCK-RESET.json',engineering(H.Core,Path(base['library']),Path(plan['library'])))
    verified=[]
    for name in plan['panel']:
        c=by[name]
        for k in ['input','reference','baseline_output']:
            assert sha(c[k])==c[k+'_sha256'],(name,k)
        x=np.load(c['input'],allow_pickle=False);r=np.load(c['reference'],allow_pickle=False)
        saved=np.load(c['baseline_output'],allow_pickle=False)
        y,lat=render(H.Core,Path(base['library']),c,x)
        assert np.array_equal(y.view(np.uint32),saved.view(np.uint32)),name
        actual=score(y,r,c);assert actual==c['baseline'],name
        verified.append(dict(case=name,bitexact=True,scalar_metadata_exact=True,records=len(actual['records']),latency_readbacks=lat))
        del x,r,saved,y
    dump(R/'BASELINE-IDENTITY.json',dict(complete=True,all_pass=True,cases=verified,library_sha256=sha(base['library']),candidate_reference_outputs_not_yet_rendered=True))
    SCORER.execute(R/'PLAN-FREEZE.json')

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
