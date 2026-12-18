"""Fixed sparse transfer diagnostics after W002's first invariant test."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,importlib.util,json,math
import numpy as np
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(n,v):
    with (R/n).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    f=read(R/'TRANSFER-FREEZE.json');p=read(R/'PLAN-FREEZE.json')
    assert f['runner_sha256']==sha(__file__)
    spec=importlib.util.spec_from_file_location('_w002_transfer_core',p['host']);H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
    lib=next(Path(q) for q in p['pins'] if q.endswith('/root-clean-candidate/libclean.dylib'))
    rows=[]
    for c in p['cases']:
        x=np.load(c['input']).astype(float);ref=np.load(c['reference']).astype(float);cur=np.load(c['current_prediction']).astype(float)
        arrays=[]
        with H.Core(lib,c['rate']) as h:
            for a,z,params in zip(c['bounds'],c['bounds'][1:],c['controls']):
                params=dict(params);params['bypass']=False
                for at in range(a,z,128):arrays.append(h.process(np.asarray(x[at:min(at+128,z)],np.float32),params))
        active=np.concatenate(arrays).astype(float)
        before=c['bounds'][1];plateau=ref[before-round(.1*c['rate']):before].mean(axis=0)
        denom=plateau-x[0];events=[]
        for j,start in enumerate(c['bounds'][1:-1],1):
            stop=c['bounds'][j+1];enter=c['controls'][j]['bypass'];samples=[]
            offsets=sorted(set(f['offsets_samples']+[round(t*c['rate']/1000.) for t in f['offsets_ms']]))
            for offset in offsets:
                at=start+offset
                if at>=stop:continue
                ac=active[at]-x[at];rr=ref[at]-x[at];cc=cur[at]-x[at]
                valid=abs(ac)>1e-5
                samples.append(dict(offset=offset,milliseconds=1000.*offset/c['rate'],input=x[at].tolist(),
                   reference_output=ref[at].tolist(),current_output=cur[at].tolist(),
                   reference_over_current_wet=[float(rr[ch]/ac[ch]) if valid[ch] else None for ch in [0,1]],
                   current_over_current_wet=[float(cc[ch]/ac[ch]) if valid[ch] else None for ch in [0,1]],
                   reference_over_measured_reference_plateau=[float(rr[ch]/denom[ch]) if abs(denom[ch])>1e-5 else None for ch in [0,1]]))
            events.append(dict(segment=j,frame=start,bypass=enter,samples=samples))
        rows.append(dict(name=c['name'],rate=c['rate'],input_is_constant=bool(np.all(x==x[0])),
                         mid_rms=float(np.sqrt(np.mean((.5*(x[:,0]+x[:,1]))**2))),
                         side_rms=float(np.sqrt(np.mean((.5*(x[:,0]-x[:,1]))**2))),
                         pre_first_bypass_reference_plateau=plateau.tolist(),events=events))
    dump('TRANSFER-RESULT.json',dict(complete=True,cases=rows,new_reference_queries=0,no_source_changes=True,
         scope='Diagnostic amplitude ratios only. No fitting, time shift or acceptance-array changes. Plateau normalization is a measurement, not waveform scaling.'))
    for c in rows:
        for e in c['events']:
            print(c['name'],'BYPASS',e['bypass'],[(s['milliseconds'],s['reference_over_measured_reference_plateau'][0],s['current_over_current_wet'][0]) for s in e['samples'] if s['milliseconds'] in [0.,1.,5.,10.,20.,50.,100.]],flush=True)
if __name__=='__main__':main()
