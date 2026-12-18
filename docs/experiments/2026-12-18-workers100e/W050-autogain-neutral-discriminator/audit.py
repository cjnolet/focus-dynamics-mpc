"""Independent cached-array determinant audit; never imports experiment/DSP."""
from pathlib import Path
import hashlib, json, math, sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent
W=R.parent
O=W/'oracle07-autogain-routing/reference'
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    freeze=read(R/'AUDIT-FREEZE.json')
    for p,h in freeze['pins'].items():assert sha(p)==h,p
    original=read(R/'PLAN-FREEZE.json')
    for p,h in original['pins'].items():assert sha(p)==h,p
    rows=read(R/'REFERENCE-DISCRIMINATOR.json')
    cases={c['name']:c for c in read(O/'capture-plan.json')['cases']}
    host={c['name']:c for c in read(O/'HOST-REPORT.json')['cases']}
    checks=0;maxdiff=0.;summary=[]
    for name,row in rows['pairs'].items():
        knee,rate_text=name.split('-r');rate=int(rate_text)
        cm,ca=[cases[f'w038-{knee}-{mode}-r{rate:06d}'] for mode in ['manual','auto']]
        x=np.load(cm['input'],allow_pickle=False).astype(float)
        ym,ya=[np.fromfile(O/host[c['name']]['output'],np.float32).reshape(-1,2).astype(float) for c in [cm,ca]]
        p=cm['actual_exposed_core_controls'][0]
        target=float(np.float32(p['mix']))*.01
        alpha=1-math.exp(-1/(rate*.020))
        n=np.arange(1,len(x)+1,dtype=float)
        b=target+(1-target)*np.power(1-alpha,n)
        dry=(1-b[:,None])*x
        u=ym-dry;v=ya-dry
        det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        uf=2.**-24;ud=2.**-53
        a_f=float(np.float32(alpha));t_f=float(np.float32(target))
        q=max(1-alpha,1-a_f)
        local=(4*uf*max(1.,abs(target))+abs(a_f-alpha)*abs(1-target)+a_f*abs(t_f-target))
        db=local*(1-np.power(q,n))/(1-q)
        em=16*uf*(abs(ym)+abs(dry));ea=16*uf*(abs(ya)+abs(dry))
        B=x[:,0]*(ym[:,1]-ya[:,1])+x[:,1]*(ya[:,0]-ym[:,0])
        budget=(abs(u[:,0])*ea[:,1]+abs(v[:,1])*em[:,0]+em[:,0]*ea[:,1]+
                abs(u[:,1])*ea[:,0]+abs(v[:,0])*em[:,1]+em[:,1]*ea[:,0]+
                abs(B)*db+32*ud*(abs(u[:,0]*v[:,1])+abs(u[:,1]*v[:,0])+1e-30))
        denom=np.hypot(u[:,0],u[:,1])*np.hypot(v[:,0],v[:,1])
        sine=np.divide(det,denom,out=np.zeros_like(det),where=denom>0)
        for old in row['invariant']['records']:
            a,z=old['bounds'];d=det[a:z];bu=budget[a:z]
            ex=np.maximum(abs(d)-bu,0.)
            values=dict(determinant_rms=math.sqrt(math.fsum(float(t)*float(t) for t in d)/(z-a)),
                determinant_peak=float(np.max(abs(d))),maximum_rounding_budget=float(np.max(bu)),
                rms_positive_excess=math.sqrt(math.fsum(float(t)*float(t) for t in ex)/(z-a)),
                normalized_sine_rms=math.sqrt(math.fsum(float(t)*float(t) for t in sine[a:z])/(z-a)),
                normalized_sine_peak=float(np.max(abs(sine[a:z]))))
            for key,val in values.items():
                delta=abs(val-old[key]);maxdiff=max(maxdiff,delta)
                assert delta<=1e-10+1e-10*abs(old[key]),(name,old['label'],key,delta)
                checks+=1
            count=int(np.count_nonzero(ex>0));zeros=int(np.count_nonzero(denom[a:z]==0))
            assert count==old['excess_frames'] and zeros==old['zero_denominator_frames']
            assert bool(values['rms_positive_excess']>1e-7 and count/(z-a)>=.01)==old['robust_rejection']
            checks+=3
        assert bool(max(float(np.max(abs(ym))),float(np.max(abs(ya))))<.9)==row['invariant']['headroom_pass']
        assert np.isfinite(det).all();checks+=2
        # Independent fsum determinant on deliberately dispersed frames.
        for at in np.linspace(0,len(x)-1,257,dtype=int):
            d=math.fsum([float(u[at,0])*float(v[at,1]),-float(u[at,1])*float(v[at,0])])
            assert abs(d-det[at])<=1e-18;checks+=1
        summary.append(dict(pair=name,records=len(row['invariant']['records']),all_pass=True))
    target=read(R/'TARGET-TEST.json')
    assert target['checks']==len(target['rows'])==660 and target['all_pass']
    for row in target['rows']:
        assert row['exact_float32_bits'] and row['process_error']<=4e-12
        assert np.float32(row['python']).view(np.uint32)==np.float32(row['actual_table']).view(np.uint32)
        checks+=2
    assert read(R/'BLEND-TEST-v2.json')['all_pass'] and read(R/'MOCK-TEST.json')['all_pass']
    assert read(R/'CORE-TEST.json')['all_pass']
    assert (R/'BLEND-TEST.json').read_bytes()==b''
    assert rows['original_W038_verdict_retained']=='INCONCLUSIVE_GUARD_FAILURE'
    assert not list(R.rglob('*.npy')) and not list(R.rglob('*.f32')) and not list(R.rglob('*.wav'))
    checks+=8
    for p,h in freeze['pins'].items():assert sha(p)==h,p
    result=dict(complete=True,all_pass=True,checks=checks,pairs=summary,
        maximum_scalar_difference=maxdiff,
        independence='No experiment/scorer/DSP helper imported; raw captures decoded independently; closed-form blend instead of recursive blend; fsum reductions and dispersed determinant products.',
        full_audio_or_architecture_acceptance=False,reference_calls=0,new_audio_files=0)
    with (R/'AUDIT.json').open('x') as f:f.write(json.dumps(result,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':main()
