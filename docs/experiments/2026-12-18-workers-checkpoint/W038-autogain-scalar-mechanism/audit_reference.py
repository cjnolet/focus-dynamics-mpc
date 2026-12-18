"""Independent scalar/decision audit of W038's frozen reference result.

Reuses the frozen forward predictor, independently projects/reduces all metrics
with math.fsum, and independently implements interpretation gates. A separate
closed-form constant-control state check audits the prescribed recurrence.
No vendor load, DSP rendering, fitted coefficient or saved audio array.
"""
from pathlib import Path
import importlib.util,math,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_w038_audit_adapter',R/'root_capture_adapter.py')
A=importlib.util.module_from_spec(s);s.loader.exec_module(A);E=A.E

def independent_metric(y,r):
    e=np.asarray(y,np.float64)-np.asarray(r,np.float64);r=np.asarray(r,np.float64)
    ee=math.fsum(float(v)*float(v) for v in e.flat);rr=math.fsum(float(v)*float(v) for v in r.flat)
    norm=math.sqrt(rr);en=math.sqrt(ee);rel=en/max(norm,1e-20);peak=max(abs(float(v)) for v in e.flat)
    return dict(relative_rms=rel,absolute_rms=math.sqrt(ee/e.size),peak_error=peak,
        reference_zero_energy=norm==0.,relative_rms_defined=norm>0.,relative_rms_denominator=max(norm,1e-20),
        relative_rms_denominator_floored=norm<1e-20,relative_rms_unfloored_value=en/norm if norm else None,
        strict=rel<=1e-4 and peak<=1e-4,strong_disagreement=rel>1e-3 and peak>1e-5)

def run():
    A.verify_original();result=E.read(R/'REFERENCE-RESULT.json');manifest=E.read(R/'REFERENCE-RESULT-MANIFEST.json')
    by={c['name']:c for c in manifest['cases']};proposal=E.read(R/'CAPTURE-PROPOSAL.json');cs={c['name']:c for c in proposal['cases']}
    audit=[];maxdiff=0.;derived={}
    for pair in proposal['pairs']:
        cm,ca=cs[pair['manual']],cs[pair['auto']];x=E.generate(cm)
        for c in [cm,ca]:assert E.sha(by[c['name']]['reference'])==by[c['name']]['reference_sha256']
        ym=np.fromfile(by[cm['name']]['reference'],np.float32).reshape(-1,2)
        ya=np.fromfile(by[ca['name']]['reference'],np.float32).reshape(-1,2)
        pm,pa=by[cm['name']]['actual_process_controls'],by[ca['name']]['actual_process_controls']
        pred,raw=E.forward(ym,x,cm,ca,pm,pa);reported=result['pairs'][pair['name']]
        metrics=[]
        for r in reported['records']:
            a,z=r['bounds'];arrays=[]
            for q in [pred,ya]:
                if r['quantity']=='stereo':v=q[a:z].astype(float)
                elif r['quantity']=='mid':v=.5*q[a:z,0].astype(float)+.5*q[a:z,1].astype(float)
                else:v=.5*q[a:z,0].astype(float)-.5*q[a:z,1].astype(float)
                arrays.append(v)
            m=independent_metric(*arrays)
            for k,v in m.items():
                if isinstance(v,bool) or v is None:assert v==r[k],(pair['name'],r['label'],k)
                else:
                    delta=abs(v-r[k]);maxdiff=max(maxdiff,delta);assert delta<=1e-11*max(1,abs(v)),(pair['name'],r['label'],k,delta)
            metrics.append(dict(label=r['label'],quantity=r['quantity'],**m))
        prefix=next(r for r in metrics if r['label']=='side_prefix' and r['quantity']=='stereo')
        prefixpass=prefix['relative_rms']<=1e-4 and prefix['peak_error']<=1e-6
        headroom=all(max(abs(float(v)) for v in a.flat)<.9 for a in [ym,ya,raw])
        assert prefixpass==reported['prefix_guard_pass'] and headroom==reported['headroom_pass']
        for threshold,count in reported['counts'].items():
            for key,y in [('manual',ym),('auto',ya),('prediction',pred)]:assert int(np.count_nonzero(abs(y.astype(float))>=float(threshold)))==count[key]
        closed=[]
        for c,pc in [(cm,pm),(ca,pa)]:
            g,b=E.states(c,pc);n=np.arange(1,c['frames']+1,dtype=float);k=1-math.exp(-1/(c['rate']*.020))
            gt=E.target(pc[0]);bt=float(np.float32(pc[0]['mix']))*.01
            gc=gt+(1-gt)*np.power(1-k,n);bc=bt+(1-bt)*np.power(1-k,n)
            delta=max(float(np.max(abs(g-gc))),float(np.max(abs(b-bc))));assert delta<1e-11
            closed.append(dict(case=c['name'],max_recurrence_closed_form_difference=delta))
        derived[pair['name']]=dict(prefix_guard_pass=prefixpass,headroom_pass=headroom,metrics=metrics)
        audit.append(dict(pair=pair['name'],records=len(metrics),prefix=prefix,headroom_pass=headroom,prefix_guard_pass=prefixpass,
            closed_form_state_checks=closed,all_counts_and_zero_flags_exact=True))
        del x,ym,ya,pred,raw
    guards=all(r['prefix_guard_pass'] and r['headroom_pass'] for r in derived.values())
    strong=[]
    if guards:
        for knee in ['hard','soft']:
            for label in cs[proposal['pairs'][0]['manual']]['windows']:
                rr=[next(m for m in derived[f'{knee}-r{rate:06d}']['metrics'] if m['label']==label and m['quantity']=='stereo') for rate in [48000,96000]]
                if all(m['relative_rms']>1e-3 and m['peak_error']>1e-5 for m in rr):strong.append([knee,label])
    verdict='INCONCLUSIVE_GUARD_FAILURE' if not guards else 'FALSIFIED_RESTRICTED_KNOWN_LAW_POSTSCALAR' if strong else 'NOT_REJECTED_ON_REGISTERED_PANEL' if all(m['strict'] for r in derived.values() for m in r['metrics']) else 'UNRESOLVED_INTERMEDIATE_RESIDUAL'
    assert verdict==result['decision']['status']
    A.verify_original();E.dump(R/'REFERENCE-INDEPENDENT-AUDIT.json',dict(complete=True,verdict='PASS',
        independently_reduced_records=sum(r['records'] for r in audit),cases=audit,max_numeric_reduction_difference=maxdiff,
        independent_interpretation=verdict,original_predictor_reused=True,scalar_reductions_and_decisions_independent=True,
        source_and_original_final_pins_unchanged=True,new_reference_calls=0,new_core_renders=0,audio_arrays_saved=0,
        audit_source_sha256=E.sha(Path(__file__)),reference_result_sha256=E.sha(R/'REFERENCE-RESULT.json')))
    print('AUDIT_PASS',verdict,'records',sum(r['records'] for r in audit),'maxdiff',maxdiff,flush=True)

if __name__=='__main__':run()
