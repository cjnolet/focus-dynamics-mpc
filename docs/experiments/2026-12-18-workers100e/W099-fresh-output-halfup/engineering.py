"""No vendor loads: exact candidate/reducer and schema checks for W099."""
from pathlib import Path
import hashlib, importlib.util, math, sys
sys.dont_write_bytecode=True
s=importlib.util.spec_from_file_location('_w099_protocol',Path(__file__).with_name('protocol.py'))
P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
np=P.np

def render(c,block,frames=None):
    CH=P.module(P.HOST,'_w099_core');SC=P.module(P.M/'parallel20d/independent-denormal-review/scoped_core.py','_w099_scope')
    Core=SC.make_scoped_core(CH.Core,P.M/'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    count=c['frames'] if frames is None else frames;x=P.generate(c);y=np.empty((count,2),np.float32)
    with Core(P.W/'W094-physical-output-halfup/libcandidate.dylib',c['rate']) as core:
        assert core.latency==0
        for a,z,p in zip(c['bounds'],c['bounds'][1:],c['actual_exposed_core_controls']):
            for n in range(a,min(z,count),block):
                end=min(n+block,z,count);y[n:end]=core.process(x[n:end],p)
        calls=core.scope_calls
    return y,calls

def main():
    P.verify();rows=[];checks=[]
    for c in P.cases():
        x=P.generate(c)
        assert x.dtype==np.float32 and np.isfinite(x).all() and np.count_nonzero(x[:,0]+x[:,1])==0
        assert np.all(abs(x)==2.**-7) and np.any(x[0]!=0.)
        # The independently written piecewise physical reconstruction must agree
        # bit-for-bit with the established schema inverse for every actual knob.
        for i,(n,a) in enumerate(zip(c['expected_normalized_readbacks'],c['actual_exposed_core_controls'])):
            v=float(np.float32((n['output']-.5)*(60. if n['output']<=.5 else 48.)))
            assert np.float32(v).view(np.uint32)==np.float32(a['output']).view(np.uint32)
            checks.append(dict(rate=c['rate'],segment=i,normalized=n['output'],actual=v,physical_halfup=float(P.qdb(v)),exact_decimal_half=v*10.%1.==.5,ordinal_exact_half=float(np.float32(np.float32(v)*np.float32(10)))%1.==.5))
        pred,events=P.predict(c,'physical_halfup');core,calls=render(c,128)
        error=float(np.max(abs(pred.astype(float)-core.astype(float))))
        assert error<=1e-8 and np.isfinite(core).all()
        bits=bool(np.array_equal(pred.view(np.uint32),core.view(np.uint32)))
        assert int(np.flatnonzero(np.any(core!=0.,axis=1))[0])==0
        for block in (1,37,512):
            part,unused=render(c,block,1024);assert np.array_equal(part.view(np.uint32),core[:1024].view(np.uint32))
        reset,unused=render(c,128,1024);assert np.array_equal(reset.view(np.uint32),core[:1024].view(np.uint32))
        rows.append(dict(name=c['name'],frames=c['frames'],rate=c['rate'],predictor_error=error,predictor_bitexact=bits,API_latency=0,input_onset=0,output_onset=0,partition_blocks=[1,37,512],prefix_frames=1024,reset_bitexact=True,scope_calls=calls,
            generated_input_raw_sha256=hashlib.sha256(x.tobytes()).hexdigest()))
        del x,pred,core,part,reset
    P.verify();P.dump(P.R/'ENGINEERING.json',dict(complete=True,all_pass=True,cases=rows,independent_bipolar_rows=checks,independent_bipolar_checks=len(checks),candidate_audio_saved=0,vendor_loads=0))
    print('ENGINEERING_PASS',sum(c['frames'] for c in P.cases()),flush=True)

if __name__=='__main__':main()
