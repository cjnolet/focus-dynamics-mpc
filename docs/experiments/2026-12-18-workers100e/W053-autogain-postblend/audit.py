"""Independent standard-library reimplementation of W053 decisive reductions."""
from pathlib import Path
from array import array
import datetime, hashlib, json, math, struct

R=Path(__file__).resolve().parent
O=R.parent/'oracle07-autogain-routing/reference'
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
f32=lambda x:struct.unpack('f',struct.pack('f',x))[0]

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    result=read(R/'RESULT.json')
    payload=read(O/'capture-plan.json')
    host={c['name']:c for c in read(O/'HOST-REPORT.json')['cases']}
    cases={c['name']:c for c in payload['cases']}
    freeze=dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        purpose='Independently reconstruct four fixed predictions and their raw hashes, decisive full stereo/MID/SIDE and prefix stereo metrics, active determinant reductions and verdict. No NumPy, DSP or original runner import.',
        result_sha256=sha(R/'RESULT.json'),source_sha256=sha(__file__),
        checks='Predictions byte-exact. Scalar RR/peak/ABS <=1e-12 absolute difference; scalar rejection criteria independently identical. Whole relevant windows scored without masking.',
        original_plan_unchanged=True,new_reference_calls=0)
    with (R/'AUDIT-FREEZE.json').open('x') as f:f.write(json.dumps(freeze,indent=2)+'\n')
    rows=[]
    for name,record in result['pairs'].items():
        knee,rate=name.split('-r');rate=int(rate)
        cm=cases[f'w038-{knee}-manual-r{rate:06d}'];ca=cases[f'w038-{knee}-auto-r{rate:06d}']
        m=array('f');m.frombytes((O/host[cm['name']]['output']).read_bytes())
        a=array('f');a.frombytes((O/host[ca['name']]['output']).read_bytes())
        p=ca['actual_exposed_core_controls'][0]
        t=f32(-42.)
        offset,divisor=(f32(14.4),f32(3.05)) if knee=='hard' else (f32(2.4),f32(4.14))
        db=f32(max(0.,f32(f32(-t-offset)/divisor)))
        pos=(float(db)+120.)*200.;ix=int(pos)
        lo=f32(10.**((-120.+.005*ix)/20.));hi=f32(10.**((-120.+.005*(ix+1))/20.))
        target=f32(lo+(pos-ix)*(hi-lo))
        assert target==record['makeup_only_target']
        alpha=1.-math.exp(-1./(rate*.020));h=1.;prediction=array('f')
        for frame in range(ca['frames']):
            h+=(target-h)*alpha
            prediction.append(max(-.99,min(.99,h*m[2*frame])))
            prediction.append(max(-.99,min(.99,h*m[2*frame+1])))
        digest=hashlib.sha256(prediction.tobytes()).hexdigest()
        assert digest==record['prediction_raw_sha256']
        metrics=[]
        for label,bounds,quantity in [('full',[0,ca['frames']],q) for q in ['stereo','mid','side']]+[('side_prefix',[0,2*rate],'stereo')]:
            start,end=bounds
            if quantity=='stereo':
                yy=prediction[2*start:2*end];rr=a[2*start:2*end]
            else:
                sign=1. if quantity=='mid' else -1.
                yy=[.5*(prediction[2*i]+sign*prediction[2*i+1]) for i in range(start,end)]
                rr=[.5*(a[2*i]+sign*a[2*i+1]) for i in range(start,end)]
            se=math.fsum((y-r)**2 for y,r in zip(yy,rr));sr=math.fsum(r*r for r in rr)
            absolute=math.sqrt(se/len(yy));relative=math.sqrt(se)/max(math.sqrt(sr),1e-20)
            peak=max(abs(y-r) for y,r in zip(yy,rr))
            saved=next(x for x in record['records'] if x['label']==label and x['quantity']==quantity)
            diffs={k:abs(v-saved[k]) for k,v in [('absolute_rms',absolute),('relative_rms',relative),('peak_error',peak)]}
            assert all(v<=1e-12 for v in diffs.values()),diffs
            metrics.append(dict(label=label,quantity=quantity,differences=diffs,
                                strict=relative<=1e-4 and peak<=1e-4))
        u=2.**-24;ud=2.**-53
        excess=[];ds=[];count=0
        for i in range(2*rate,15*rate//4):
            ml,mr=m[2*i:2*i+2];al,ar=a[2*i:2*i+2]
            d=ml*ar-mr*al
            eml,emr,eal,ear=[16*u*abs(v) for v in [ml,mr,al,ar]]
            budget=(abs(ml)*ear+abs(ar)*eml+eml*ear+abs(mr)*eal+abs(al)*emr+emr*eal+32*ud*(abs(ml*ar)+abs(mr*al)+1e-30))
            e=max(abs(d)-budget,0.);excess.append(e*e);ds.append(d*d);count+=e>0.
        rms=math.sqrt(math.fsum(excess)/len(excess));fraction=count/len(excess)
        saved=next(x for x in record['scalar_invariant']['records'] if x['label']=='active_all')
        assert abs(rms-saved['rms_positive_excess'])<=1e-15 and fraction==saved['excess_fraction']
        assert (rms>1e-7 and fraction>=.01)==saved['robust_rejection']
        full=next(x for x in record['records'] if x['label']=='full' and x['quantity']=='stereo')
        rows.append(dict(pair=name,prediction_raw_sha256=digest,prediction_bitexact=True,
            metrics=metrics,active_determinant_rms_excess=rms,active_excess_fraction=fraction,
            fixed_model_strong=full['relative_rms']>1e-3 and full['peak_error']>1e-5,
            arbitrary_final_scalar_rejected=rms>1e-7 and fraction>=.01))
        del m,a,prediction,excess,ds,yy,rr
    assert result['headroom_guards_pass'] and all(x['fixed_model_strong'] and x['arbitrary_final_scalar_rejected'] for x in rows)
    audit=dict(complete=True,all_pass=True,rows=rows,fixed_verdict_reconstructed=result['verdict'],
        original_W038_W050_unchanged=True,audio_arrays_saved=0,new_reference_calls=0,
        scope='Four byte-exact fixed predictions,16 decisive waveform reductions,4 independent active scalar-free reductions and both two-rate verdicts. This does not claim independent recomputation of all120 reported waveform reductions.')
    with (R/'AUDIT.json').open('x') as f:f.write(json.dumps(audit,indent=2,allow_nan=False)+'\n')
    print('AUDIT PASS',len(rows),'pairs')

if __name__=='__main__':main()
