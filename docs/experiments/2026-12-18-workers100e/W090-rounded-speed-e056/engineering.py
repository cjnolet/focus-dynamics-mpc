from pathlib import Path
import ctypes, hashlib, importlib.util, json, shutil, subprocess, sys
sys.dont_write_bytecode=True
import numpy as np
L=Path(__file__).resolve().parent
P=L.parent
def module(p,n):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
C=module(P/'common.py','_w090_common')
H=module(Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py'),'_w090_host')
def execute():
    plan=C.read(L/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert C.sha(p)==h,p
    assert shutil.disk_usage(L).free>=4*1024**3
    cpp=subprocess.run([str(L/'engineering')],capture_output=True,text=True)
    assert cpp.returncode==0,cpp.stderr
    integer=json.loads(cpp.stdout);assert integer['failures']==0
    C.dump(L/'INTEGER-DOMAIN.json',integer)
    B=C.read(P/'BASELINE.json');by={c['name']:c for c in B['cases']}
    exact=[]
    for name in plan['target_cases']:
        c=by[name];x=np.load(c['input'],allow_pickle=False);ref=np.load(c['reference'],allow_pickle=False)
        y,lat=C.render(H.Core,L/'libbaseline.dylib',c,x)
        old=np.load(c['baseline_output'],allow_pickle=False)
        assert np.array_equal(y.view(np.uint32),old.view(np.uint32)),name
        scalar=C.score(y,ref,c)
        assert scalar==c['baseline'],name
        # Independent scalar loop/fsum on64 fixed leading stereo frames of fullrecord.
        import math
        yr=y[:64].astype(float).ravel();rr=ref[:64].astype(float).ravel();err=yr-rr
        own_abs=math.sqrt(math.fsum(float(v)*float(v)for v in err)/len(err))
        primary=C.metric(y[:64],ref[:64])
        assert abs(own_abs-primary['absolute_rms'])<=1e-15+1e-13*own_abs
        exact.append(dict(case=name,bitexact=True,all_scalar_records_exact=True,records=len(scalar['records']),scalar_prefix_check=True))
        del x,ref,y,old
    C.dump(L/'BASELINE26-PREFLIGHT.json',dict(complete=True,cases=exact,full=26,records=sum(v['records']for v in exact),bitexact=True,scalar_exact=True))
    checks=[];onsets=[]
    speeds=[1.,1.499,1.5,1.501,2.5,3.5,5.5,10.25,399.5,400.,-100.,1000.,float('nan'),float('inf'),-float('inf')]
    def process(lib,rate,x,p,block,reset=False):
        with H.Core(lib,rate) as h:
            assert h.latency==0
            if reset:
                h.process(x,p)
                h.lib.focus_core_reset.argtypes=[ctypes.c_void_p];h.lib.focus_core_reset.restype=None
                h.lib.focus_core_reset(h.handle)
            y=np.concatenate([h.process(x[i:i+block],p)for i in range(0,len(x),block)])
            assert h.lib.focus_core_latency(h.handle)==0
        assert np.isfinite(y).all()
        return y
    for rate in [44100,48000,96000]:
        t=np.arange(4096,dtype=np.float64)/rate
        x=np.stack([.18*np.sin(2*np.pi*197*t),.13*np.cos(2*np.pi*713*t)],axis=1).astype(np.float32)
        for speed in speeds:
            p=dict(threshold=-24.,auto_gain='Auto ',speed=speed,knee='Soft ',mix=63.,priority=8.,tilt=-3.)
            y=process(L/'libcandidate.dylib',rate,x,p,128)
            for block in [1,37,511]:
                q=process(L/'libcandidate.dylib',rate,x,p,block)
                assert np.array_equal(y.view(np.uint32),q.view(np.uint32)),(rate,speed,block)
                checks.append(dict(rate=rate,speed=str(speed),block=block,finite=True,bitexact=True))
            q=process(L/'libcandidate.dylib',rate,x,p,128,reset=True)
            assert np.array_equal(y.view(np.uint32),q.view(np.uint32)),('reset',rate,speed)
            checks.append(dict(rate=rate,speed=str(speed),reset_bitexact=True))
        x=np.zeros((256,2),np.float32);x[37]=[.2,-.13]
        for mode,p in [('neutral',dict(threshold=0.,auto_gain='Manual ',speed=1.5)),('bypass',dict(threshold=-30.,bypass=True,speed=2.5)),('compression',dict(threshold=-30.,auto_gain='Manual ',speed=6.5))]:
            y=process(L/'libcandidate.dylib',rate,x,p,37)
            nz=np.flatnonzero(np.any(y!=0,axis=1));assert len(nz) and int(nz[0])==37
            onsets.append(dict(rate=rate,mode=mode,input_onset=37,output_onset=int(nz[0]),API_latency=0))
    C.dump(L/'MINIMAL-ENGINEERING.json',dict(complete=True,all_pass=True,checks=checks,onsets=onsets,saved_audio=0,API0=True,latency_scope='Input-relative first signal and API only; causal envelope/filterphase separate.'))
if __name__=='__main__':execute()
