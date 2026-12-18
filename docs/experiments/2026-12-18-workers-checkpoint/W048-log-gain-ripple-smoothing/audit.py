from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast, hashlib, json, math
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())

def write(p,value):
    with Path(p).open('x') as stream:
        stream.write(json.dumps(value,indent=2,allow_nan=False)+'\n')

def main():
    freeze=read(R/'AUDIT-FREEZE.json')
    for p,h in freeze['pins'].items():
        assert sha(p)==h,p
    plan=read(R/'PLAN-FREEZE.json')
    result=read(R/'science/RESULT.json')
    panel=read(R/'science/PANEL.json')
    rows={name:read(pin['path']) for name,pin in result['cases'].items()}
    assert list(rows)==plan['panel'] and len(rows)==21
    strict=[];material=[];clipping=[];positive=[];zeros=[]
    strict_counts={'baseline':0,'candidate':0}
    named=aliases=records=0
    for name,row in rows.items():
        assert row['all_candidate_audio_discarded']
        for ix,(old,new) in enumerate(zip(row['baseline']['records'],row['candidate']['records'])):
            records+=1
            assert all(old.get(k)==new.get(k) for k in ['kind','label','bounds','quantity','reference_zero_energy','relative_rms_defined','relative_rms_denominator_floored','relative_rms_denominator'])
            if ix:
                named+=old['kind']!='supplemental_alias'
                aliases+=old['kind']=='supplemental_alias'
            for label,record in [('baseline',old),('candidate',new)]:
                assert record['strict']==(record['relative_rms']<=.0001 and record['peak_error']<=.0001)
                strict_counts[label]+=record['strict']
            key=(name,ix)
            if old['strict'] and not new['strict']:
                strict.append(key)
            if new['relative_rms']-old['relative_rms']>max(.001,.05*old['relative_rms'])+1e-10 or new['peak_error']-old['peak_error']>max(.001,.05*old['peak_error'])+1e-8:
                material.append(key)
            if any(new[k]>old[k]+t for k,t in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)]):
                positive.append(dict(case=name,record=ix))
            if old['reference_zero_energy']:
                zeros.append(dict(case=name,record=ix))
        for threshold,count in row['baseline']['unexpected_clipped_channel_samples'].items():
            if row['candidate']['unexpected_clipped_channel_samples'][threshold]>count:
                clipping.append((name,threshold))
        assert all(v['before']==v['after']==0 for v in row['latency_readbacks'])
    assert strict==[(v['case'],v['record']) for v in result['strict_losses']]
    assert material==[(v['case'],v['record']) for v in result['material_regressions']]
    assert clipping==[(v['case'],v['convention']) for v in result['clipping_count_increases']]
    def mean(names):
        return {label:{key:math.fsum(rows[name][label]['records'][0][key] for name in names)/len(names) for key in ['absolute_rms','relative_rms','peak_error']} for label in ['baseline','candidate']}
    pm,tm=mean(plan['panel']),mean(plan['target_cases'])
    delta=max(abs(actual[label][key]-saved[label][key]) for actual,saved in [(pm,panel['panel_means']),(tm,panel['target_means'])] for label in actual for key in actual[label])
    assert delta<1e-15
    target=tm['candidate']['absolute_rms']<=tm['baseline']['absolute_rms']*.99 and tm['candidate']['relative_rms']<=tm['baseline']['relative_rms']*.99+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8
    means_pass=all(pm['candidate'][key]<=pm['baseline'][key]+tol for key,tol in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
    gates=not(strict or material or clipping) and means_pass
    assert bool(target)==result['primary_target_pass']==panel['primary_target_pass']
    assert bool(gates)==result['panel_regression_gates_pass']==panel['regression_gates_pass']
    assert not gates and not result['development_eligible'] and not result['full248_evaluated']
    assert result['coverage']==dict(full=len(rows),original_named=named,supplemental_prefix_aliases=aliases)
    source=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
    changed=[]
    for p in (R/'candidate/include/focus').glob('*.hpp'):
        if sha(p)!=sha(source/'include/focus'/p.name):
            changed.append(p.name)
    assert changed==['dynamics.hpp']
    assert sha(R/'candidate/tools/core_stream.cpp')==sha(source/'tools/core_stream.cpp')
    assignments=[n for n in ast.walk(ast.parse((R/'prepare.py').read_text())) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='edits' for t in n.targets)]
    assert len(assignments)==1
    edits=ast.literal_eval(assignments[0].value)
    restored=(R/'candidate/include/focus/dynamics.hpp').read_text()
    for old,new in reversed(edits):
        assert restored.count(new)==1
        restored=restored.replace(new,old)
    assert restored==(source/'include/focus/dynamics.hpp').read_text()
    patch=(R/'candidate.patch').read_text()
    assert patch.count('@@')==8 and 'std::log(double(target))' in patch and 'std::exp(logGainState[b])' in patch
    assert not any(p.suffix.lower() in ['.npy','.f64','.f32','.wav','.flac','.aiff','.mp3'] for p in R.rglob('*'))
    q2=rows['speed-dev-soft-combined-r96000-q2p0']
    material_by_case={name:sum(n==name for n,_ in material) for name in sorted({n for n,_ in material})}
    audit=dict(complete=True,all_pass=True,
        scope='Separately frozen same-worker saved-scalar gate/metadata/source audit; not a second reviewer, waveform rerender, or independently recomputed waveform metrics',
        coverage=dict(full=len(rows),original_named=named,supplemental_prefix_aliases=aliases,total_records=records),
        strict_record_counts=strict_counts,strict_losses=len(strict),material_records=len(material),material_cases=material_by_case,
        clipping_count_increases=len(clipping),clipping_count_increase_cases=sorted({n for n,_ in clipping}),
        positive_delta_records=positive,reference_zero_records=zeros,primary_target_pass=bool(target),panel_regression_gates_pass=bool(gates),panel_means_pass=bool(means_pass),
        independent_fsum_mean_max_delta=delta,target_fractional_improvements={key:1.-tm['candidate'][key]/tm['baseline'][key] for key in tm['baseline']},
        source_scope=dict(changed_headers=changed,other_headers_unchanged=7,core_transport_unchanged=True,source_edits_reversed_exact=True),
        q2=dict(baseline=q2['baseline']['records'][0],candidate=q2['candidate']['records'][0],baseline_clipping=q2['baseline']['unexpected_clipped_channel_samples'],candidate_clipping=q2['candidate']['unexpected_clipped_channel_samples']),
        all_candidate_audio_discarded=True,new_reference_calls=0)
    for p,h in freeze['pins'].items():
        assert sha(p)==h,p
    write(R/'AUDIT.json',audit)
    print(json.dumps(dict(all_pass=True,coverage=audit['coverage'],material=material_by_case,clipping_count_increases=clipping,target_fractional_improvements=audit['target_fractional_improvements']),allow_nan=False))

if __name__=='__main__':
    main()
