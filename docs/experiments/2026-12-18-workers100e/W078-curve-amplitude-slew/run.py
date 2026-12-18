from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, ctypes, json, shutil, subprocess
from decimal import Decimal, localcontext
import numpy as np

R=Path(__file__).resolve().parent
C=R.parent
sys.path.insert(0,str(C))
from common import *
import SCORER

def partition_render(Core,library,rate,x,controls,bounds,sizes):
    pieces=[]
    with Core(library,rate) as h:
        index=0
        for a,z,p in zip(bounds,bounds[1:],controls):
            at=a
            while at<z:
                end=min(z,at+sizes[index%len(sizes)])
                pieces.append(h.process(x[at:end],p));at=end;index+=1
        assert h.latency==0
    return np.concatenate(pieces)

def engineering(Core,baseline_lib,candidate_lib):
    rates=[8000,44100,48000,88200,96000,192000]
    static=[];blocks=[];resets=[]
    for rate in rates:
        n=np.arange(4096,dtype=np.float64)
        x=np.stack([.21*np.sin(2*np.pi*997*n/rate)+.03*np.cos(2*np.pi*109*n/rate),.13*np.sin(2*np.pi*1543*n/rate+.17)],axis=1).astype(np.float32)
        base=dict(threshold=-30.,auto_gain='Manual ',output=0.,speed=10.,priority=7.,tilt=-2.,priority_freq=710.,priority_on_off='On ',mix=100.)
        for shape in ['Bell ','Lo-Shelf ','Hi-Shelf ']:
            for knee in ['Hard ','Soft ']:
                p=base|dict(priority_type=shape,knee=knee)
                a=partition_render(Core,baseline_lib,rate,x,[p],[0,len(x)],[128])
                b=partition_render(Core,candidate_lib,rate,x,[p],[0,len(x)],[128])
                assert np.array_equal(a.view(np.uint32),b.view(np.uint32)),(rate,shape,knee)
                static.append(dict(rate=rate,shape=shape.strip(),knee=knee.strip(),channel_samples=int(a.size),bitexact=True))
                del a,b
        p=base|dict(knee='Hard ',priority_type='Bell ')
        controls=[p,p|dict(priority=-13.,tilt=8.,priority_freq=5700.,priority_type='Hi-Shelf '),p|dict(priority=4.,tilt=-7.,priority_freq=381.,priority_type='Lo-Shelf '),p|dict(priority_on_off='Off ',tilt=0.),p|dict(priority=11.,tilt=5.)]
        bounds=[0,37,513,1487,3072,4096]
        canonical=partition_render(Core,candidate_lib,rate,x,controls,bounds,[128])
        for sizes in [[1],[37],[3,17,512,1,128]]:
            y=partition_render(Core,candidate_lib,rate,x,controls,bounds,sizes)
            assert np.array_equal(y.view(np.uint32),canonical.view(np.uint32)),(rate,sizes)
            blocks.append(dict(rate=rate,partition=sizes,bitexact=True,channel_samples=int(y.size)))
            del y
        with Core(candidate_lib,rate) as h:
            h.lib.focus_core_reset.argtypes=[ctypes.c_void_p]
            h.lib.focus_core_reset.restype=None
            for cycle in range(2):
                h.process(x[:389],controls[1])
                h.lib.focus_core_reset(h.handle)
                pieces=[]
                for a,z,q in zip(bounds,bounds[1:],controls):
                    for at in range(a,z,128):
                        pieces.append(h.process(x[at:min(at+128,z)],q))
                y=np.concatenate(pieces)
                assert np.array_equal(y.view(np.uint32),canonical.view(np.uint32)),(rate,cycle)
                resets.append(dict(rate=rate,cycle=cycle,bitexact=True,channel_samples=int(y.size)))
                del y,pieces
        assert np.isfinite(canonical).all()
        del x,canonical
    return dict(complete=True,all_pass=True,static_initial_curve_identity=static,event_partition_checks=blocks,reset_checks=resets,
        static_identity_cases=len(static),partition_cases=len(blocks),reset_cases=len(resets),candidate_audio_saved=0)

def main():
    assert shutil.disk_usage(R).free>=4*1024**3
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():
        assert sha(p)==h,p
    process=subprocess.run([str(R/'minimal')],capture_output=True,text=True)
    (R/'minimal.stdout').write_text(process.stdout)
    (R/'minimal.stderr').write_text(process.stderr)
    assert process.returncode==0,process.stdout+process.stderr
    minimal=json.loads(process.stdout);assert minimal['all_pass']
    rate_checks=[]
    with localcontext() as ctx:
        ctx.prec=80
        span=Decimal(10)**(Decimal(18)/20)-Decimal(10)**(-Decimal(18)/20)
        for row in minimal['steps']:
            oracle=span/(Decimal('.020')*Decimal(row['rate']))
            error=abs(Decimal.from_float(row['amplitude_step'])-oracle)/oracle
            assert error<=Decimal('8e-16'),(row,error)
            rate_checks.append(dict(rate=row['rate'],scenario=row['scenario'],relative_error=float(error)))
    minimal['independent_decimal_rate_checks']=rate_checks
    minimal['independent_decimal_precision']=80
    dump(R/'MINIMAL-ENGINEERING.json',minimal)
    baseline=read(C/'BASELINE.json');by={c['name']:c for c in baseline['cases']}
    H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w078_core_host')
    dump(R/'STATIC-BLOCK-RESET.json',engineering(H.Core,Path(baseline['library']),Path(plan['library'])))
    verified=[]
    for name in plan['panel']:
        c=by[name]
        for k in ['input','reference','baseline_output']:
            assert sha(c[k])==c[k+'_sha256']
        x=np.load(c['input'],allow_pickle=False);r=np.load(c['reference'],allow_pickle=False)
        saved=np.load(c['baseline_output'],allow_pickle=False)
        y,lat=render(H.Core,Path(baseline['library']),c,x)
        assert np.array_equal(y.view(np.uint32),saved.view(np.uint32)),name
        actual=score(y,r,c);assert actual==c['baseline'],name
        verified.append(dict(case=name,bitexact=True,all_scalar_metadata_exact=True,records=len(actual['records']),latency_readbacks=lat))
        del x,r,saved,y
    dump(R/'BASELINE-IDENTITY.json',dict(complete=True,all_pass=True,cases=verified,library_sha256=sha(baseline['library']),candidate_reference_outputs_not_yet_rendered=True))
    SCORER.execute(R/'PLAN-FREEZE.json')

if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
