"""Additive post-result audit v2: scale-aware reducer agreement only; no model/gate change.
Written after first seeing root's classifier and max magnitudes; preserves them.
Never imports the experiment/scorer/host and never loads a vendor plugin.
"""
from pathlib import Path
import hashlib, json, math, sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent
O=R.parent/'oracle11-limiter-memory'
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def out(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def metric(y,r):
    a=np.asarray(y,np.float64).reshape(-1);b=np.asarray(r,np.float64).reshape(-1)
    error=a-b
    s=math.fsum(float(v)*float(v) for v in error)
    t=math.fsum(float(v)*float(v) for v in b)
    rr=math.sqrt(s)/max(math.sqrt(t),1e-20);peak=float(np.max(np.abs(error)))
    return dict(absolute_rms=math.sqrt(s/len(a)),relative_rms=rr,peak_error=peak,
        reference_zero_energy=t==0.,relative_rms_defined=t>0.,strict=rr<=1e-4 and peak<=1e-4)
def independent_input(c):
    rate=c['rate'];n=np.arange(2*rate,dtype=np.int64)
    a=(1-2*(n%2)).astype(np.float32)*np.float32(1/64)
    a[19*rate//10:]=0
    ps=[(rate//4,rate//4+1,2.),(3*rate//4,3*rate//4+rate//1000,2.),
        (5*rate//4,5*rate//4+rate//100,4.)]
    if c['context']=='overload':
        for start,stop,amp in ps:a[start:stop]=(1-2*(n[start:stop]%2)).astype(np.float32)*np.float32(amp)
    return np.stack([a,-a],axis=-1)
def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    m=read(O/'ACQUISITION-RESULT.json');result=read(O/'REFERENCE-RESULT.json')
    cases=read(R/'CAPTURE-PROPOSAL.json')['cases']; rows={};max_delta=0.;max_scaled_delta=0.;checks=0
    for i in (0,2):
        cq,co=cases[i:i+2];xq=independent_input(cq);xo=independent_input(co);rate=cq['rate']
        assert not np.any(xq.sum(axis=1)) and not np.any(xo.sum(axis=1))
        ys=[]
        for c,x,rec in zip((cq,co),(xq,xo),m['cases'][i:i+2]):
            assert hashlib.sha256(x.tobytes()).hexdigest()==c['input_raw_sha256']==rec['input_raw_sha256']
            assert sha(rec['reference_raw'])==rec['reference_raw_sha256']
            y=np.fromfile(rec['reference_raw'],np.float32).reshape(-1,2)
            assert y.shape==x.shape and np.isfinite(y).all();ys.append(y)
        yq,yo=ys;source=result['pairs'][str(rate)];memory={};packets={}
        for label,x,y in [('quiet',xq,yq),('overload',xo,yo)]:
            reference=np.minimum(np.maximum(x.astype(float),-.99),.99).astype(np.float32)
            for name,(a,z) in cq['windows'].items():
                q=metric(y[a:z],reference[a:z]);old=source['static_transfer'][label]['records'][name]
                for key in ('absolute_rms','relative_rms','peak_error'):
                    max_delta=max(max_delta,abs(q[key]-old[key]));max_scaled_delta=max(max_scaled_delta,abs(q[key]-old[key])/max(1.,abs(old[key])))
                for key in ('strict','reference_zero_energy','relative_rms_defined'):assert q[key]==old[key]
                checks+=1
        for name,(a,z) in cq['windows'].items():
            if '__' not in name:continue
            q=metric(yo[a:z],yq[a:z]);d=yo[a:z].astype(float)-yq[a:z].astype(float)
            budget=2e-7+8*(2**-23)*(np.abs(yo[a:z].astype(float))+np.abs(yq[a:z].astype(float))+np.abs(xq[a:z].astype(float)))
            excess=np.maximum(np.abs(d)-budget,0)
            er=math.sqrt(math.fsum(float(v)*float(v) for v in excess.reshape(-1))/excess.size)
            above=np.any(np.abs(d)>budget,axis=1);fraction=int(above.sum())/len(above)
            robust=er>1e-7 and q['peak_error']>1e-6 and fraction>=.01
            old=source['memory'][name]
            for key in ('absolute_rms','relative_rms','peak_error'):
                max_delta=max(max_delta,abs(q[key]-old[key]));max_scaled_delta=max(max_scaled_delta,abs(q[key]-old[key])/max(1.,abs(old[key])))
            max_delta=max(max_delta,abs(er-old['positive_excess_rms']));max_scaled_delta=max(max_scaled_delta,abs(er-old['positive_excess_rms'])/max(1.,abs(old['positive_excess_rms'])))
            assert int(above.sum())==old['above_budget_frames'] and robust==old['robust_memory']
            checks+=1;memory[name]=dict(**q,robust_memory=robust,positive_excess_rms=er,above_budget_frames=int(above.sum()))
        for p in co['packets']:
            a=p['stop'];z=a+rate//5;d=(yo[a:z].astype(float)-yq[a:z].astype(float))[:,0]
            b=(2e-7+8*(2**-23)*(np.abs(yo[a:z].astype(float))+np.abs(yq[a:z].astype(float))+np.abs(xq[a:z].astype(float))))[:,0]
            above=np.flatnonzero(np.abs(d)>b);nonzero=np.flatnonzero(d!=0.)
            # Divide by the known nonzero alternating probe, never fit a gain.
            direct_gain_difference=d/xq[a:z,0].astype(float)
            significant=direct_gain_difference[above]
            packets[p['label']]=dict(bounds=[a,z],registered_200ms_frames=rate//5,
                above_budget_unique_frames=len(above),first_above_budget_offset_samples=int(above[0]) if len(above) else None,
                last_above_budget_offset_samples=int(above[-1]) if len(above) else None,
                last_above_budget_offset_ms=1000*int(above[-1])/rate if len(above) else None,
                numerically_nonzero_frames=len(nonzero),last_numerically_nonzero_offset_samples=int(nonzero[-1]) if len(nonzero) else None,
                peak_postcontext_delta=float(np.max(np.abs(d))),
                known_probe_gain_delta_min=float(np.min(direct_gain_difference)),known_probe_gain_delta_max=float(np.max(direct_gain_difference)),
                above_budget_gain_deficit_frames=int(np.count_nonzero(significant<0.)),
                above_budget_gain_excess_frames=int(np.count_nonzero(significant>0.)),
                signed_output_delta_min=float(np.min(d)),signed_output_delta_max=float(np.max(d)),
                rms_first1ms=metric(yo[a:a+rate//1000],yq[a:a+rate//1000])['absolute_rms'],
                rms_1to5ms=metric(yo[a+rate//1000:a+rate//200],yq[a+rate//1000:a+rate//200])['absolute_rms'],
                rms_5to200ms=metric(yo[a+rate//200:z],yq[a+rate//200:z])['absolute_rms'])
        rows[str(rate)]=dict(memory=memory,packets=packets,
            unique_above_budget_frames_across_three_disjoint_200ms_contexts=sum(q['above_budget_unique_frames'] for q in packets.values()),
            all_output_MID_exact_zero=all(not np.any(y[:,0].astype(float)+y[:,1].astype(float)) for y in ys),
            quiet_full=metric(yq,xq),overload_full_vs_hardclip=metric(yo,np.clip(xo.astype(float),-.99,.99).astype(np.float32)))
        assert any(q['robust_memory'] for q in memory.values())
        del xq,xo,yq,yo,ys,x,y,reference,d,b,direct_gain_difference
    assert max_scaled_delta<1e-12
    out(R/'AUDIT.json',dict(complete=True,worker='W082',additive_postresult_audit=True,
        audit_design_after_observing_classifier_and_peak_magnitudes=True,
        no_new_model_gates_or_reference_calls=True,independent_indexwise_generator=True,
        independent_math_fsum_metrics=True,full_waveform_static_records=96,memory_records=42,
        audited_records=checks,maximum_scalar_absolute_difference=max_delta,maximum_scalar_scale_adjusted_difference=max_scaled_delta,
        reducer_agreement_tolerance='absdifference/max(1,abs(original))<1e-12; only reducer audit, never scientific gate',
        first_audit_failure_preserved='AUDIT-FIRST-FAILURE.json',all_frozen_decisions_agree=True,
        preserved_verdict=result['verdict'],pairs=rows,
        raw_data_stays_root_owned=True,saved_audio=0,
        acquisition_sha256=sha(O/'ACQUISITION-RESULT.json'),result_sha256=sha(O/'REFERENCE-RESULT.json'),
        script_sha256=sha(__file__)))
    print('W082_AUDIT_PASS',checks,max_delta,max_scaled_delta,flush=True)
if __name__=='__main__':main()
