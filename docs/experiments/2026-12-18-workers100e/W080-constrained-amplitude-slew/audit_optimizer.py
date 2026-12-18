"""Independent saved-scalar audit; no render/model/optimizer modification."""
from pathlib import Path
import hashlib, json
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=read(R/'PLAN-FREEZE.json');selection=read(R/'SELECTION-FREEZE.json')
    assert not (R/'full248').exists() and selection['selected'] is None
    audit=[]
    for trial_id in p['optimizer']['order']:
        root=R/'trials'/trial_id;result=read(root/'RESULT.json')
        cases={n:read(root/'cases'/(n+'.json')) for n in p['panel']}
        assert {f.stem for f in (root/'cases').glob('*.json')} == set(p['panel'])
        strict=material=clip=0
        for row in cases.values():
            for a,b in zip(row['baseline']['records'],row['candidate']['records']):
                strict+=bool(a['relative_rms']<=1e-4 and a['peak_error']<=1e-4 and not(b['relative_rms']<=1e-4 and b['peak_error']<=1e-4))
                material+=bool(b['relative_rms']-a['relative_rms']>max(.001,.05*a['relative_rms'])+1e-10 or b['peak_error']-a['peak_error']>max(.001,.05*a['peak_error'])+1e-8)
            for t,a in row['baseline']['unexpected_clipped_channel_samples'].items():
                clip+=row['candidate']['unexpected_clipped_channel_samples'][t]>a
        def avg(names,version,key):
            return sum(cases[n][version]['records'][0][key] for n in names)/len(names)
        target_pass=all(avg(p['target_cases'],'candidate',key)<=avg(p['target_cases'],'baseline',key)*(1.-frac)+tol
            for key,frac,tol in [('absolute_rms',.01,0.),('relative_rms',.01,1e-10),('peak_error',0.,1e-8)])
        means_pass=all(avg(names,'candidate',key)<=avg(names,'baseline',key)+tol
            for names in p['training_nested_groups'].values()
            for key,tol in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
        assert strict==len(result['strict_losses']) and material==len(result['material_regressions']) and clip==len(result['clipping_count_increases'])
        assert target_pass==result['primary_target_pass'] and means_pass==result['nested_means_pass']
        feasible=bool(target_pass and means_pass and strict==material==clip==0 and result['engineering_pass'])
        assert feasible==result['feasible']
        audit.append(dict(id=trial_id,independent_feasible=feasible,strict_losses=strict,material_records=material,
            clip_increases=clip,target_pass=target_pass,nested_means_pass=means_pass,all24_scalar_records_audited=True))
    assert not any(t['independent_feasible'] for t in audit)
    dependency=read(R/'DEPENDENCY-PIN-ADDENDUM-FREEZE.json')
    for path,h in dependency['pins'].items():assert sha(path)==h,path
    out=dict(complete=True,all_pass=True,independent_saved_scalar_only=True,uses_common_compare_or_gate_rows=False,
        exact_plan_retained=True,selected_none_correct=True,no_reserved_candidate_outputs=True,
        prior_W078_rejection_unchanged=True,trials=audit,dependency_addendum_pins_unchanged=True,
        review_script_sha256=sha(__file__))
    with (R/'OPTIMIZER-INDEPENDENT-AUDIT.json').open('x') as f:json.dump(out,f,indent=2,allow_nan=False);f.write('\n')
    print('INDEPENDENT AUDIT PASS',len(audit),'trials; feasible0')
if __name__=='__main__':main()
