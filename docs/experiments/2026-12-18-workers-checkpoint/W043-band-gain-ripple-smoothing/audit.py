from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime,hashlib,json,math
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def write(p,o):
    with Path(p).open('x') as f:f.write(json.dumps(o,indent=2,allow_nan=False)+'\n')

def main():
    freeze=read(R/'AUDIT-FREEZE.json')
    for p,h in freeze['pins'].items():assert sha(p)==h,p
    plan=read(R/'PLAN-FREEZE.json');result=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    rows={n:read(R/'science/cases'/(n+'.json')) for n in result['cases']}
    assert list(rows)==plan['panel'] and len(rows)==21
    strict=[];material=[];clipping=[];positive=[];zeros=[];strictCounts={'baseline':0,'candidate':0}
    named=aliases=records=0
    for n,row in rows.items():
        assert row['all_candidate_audio_discarded']
        for ix,(a,z) in enumerate(zip(row['baseline']['records'],row['candidate']['records'])):
            records+=1
            assert all(a.get(k)==z.get(k) for k in ['kind','label','bounds','quantity','reference_zero_energy','relative_rms_defined','relative_rms_denominator_floored'])
            if ix:named+=a['kind']!='supplemental_alias';aliases+=a['kind']=='supplemental_alias'
            for label,v in [('baseline',a),('candidate',z)]:
                assert v['strict']==(v['relative_rms']<=.0001 and v['peak_error']<=.0001)
                strictCounts[label]+=v['strict']
            key=(n,ix)
            if a['strict'] and not z['strict']:strict.append(key)
            if z['relative_rms']-a['relative_rms']>max(.001,.05*a['relative_rms'])+1e-10 or z['peak_error']-a['peak_error']>max(.001,.05*a['peak_error'])+1e-8:material.append(key)
            if any(z[k]>a[k]+t for k,t in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)]):positive.append(dict(case=n,record=ix))
            if a['reference_zero_energy']:zeros.append(dict(case=n,record=ix))
        for t,v in row['baseline']['unexpected_clipped_channel_samples'].items():
            if row['candidate']['unexpected_clipped_channel_samples'][t]>v:clipping.append((n,t))
        assert all(v['before']==v['after']==0 for v in row['latency_readbacks'])
    assert strict==[(v['case'],v['record']) for v in result['strict_losses']]
    assert material==[(v['case'],v['record']) for v in result['material_regressions']]
    assert clipping==[(v['case'],v['convention']) for v in result['clipping_count_increases']]
    def mean(names):
        return {label:{k:math.fsum(rows[n][label]['records'][0][k] for n in names)/len(names) for k in ['absolute_rms','relative_rms','peak_error']} for label in ['baseline','candidate']}
    pm,tm=mean(plan['panel']),mean(plan['target_cases'])
    delta=max(abs(m[l][k]-saved[l][k]) for m,saved in [(pm,panel['panel_means']),(tm,panel['target_means'])] for l in m for k in m[l])
    assert delta<1e-15
    target=tm['candidate']['absolute_rms']<=tm['baseline']['absolute_rms']*.99 and tm['candidate']['relative_rms']<=tm['baseline']['relative_rms']*.99+1e-10 and tm['candidate']['peak_error']<=tm['baseline']['peak_error']+1e-8
    meansPass=all(pm['candidate'][k]<=pm['baseline'][k]+t for k,t in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
    gates=not(strict or material or clipping) and meansPass
    assert bool(target)==result['primary_target_pass']==panel['primary_target_pass']
    assert bool(gates)==result['panel_regression_gates_pass']==panel['regression_gates_pass']
    assert not gates and not result['development_eligible'] and not result['full248_evaluated']
    assert result['coverage']==dict(full=len(rows),original_named=named,supplemental_prefix_aliases=aliases)
    source=Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
    changed=[]
    for p in (R/'candidate/include/focus').glob('*.hpp'):
        if sha(p)!=sha(source/'include/focus'/p.name):changed.append(p.name)
    assert changed==['dynamics.hpp']
    assert sha(R/'candidate/tools/core_stream.cpp')==sha(source/'tools/core_stream.cpp')
    patch=(R/'candidate.patch').read_text()
    assert patch.count('@@')==8 and 'bandGainSmoothing' in patch and 'if(target==1.f)' in patch
    assert not any(p.suffix.lower() in ['.npy','.f64','.f32','.wav','.flac','.aiff','.mp3'] for p in R.rglob('*'))
    improvement={k:1.-tm['candidate'][k]/tm['baseline'][k] for k in tm['baseline']}
    q2=rows['speed-dev-soft-combined-r96000-q2p0']
    audit=dict(complete=True,all_pass=True,scope='Separate same-worker saved-scalar gate/metadata/source audit; no rerender or independently recomputed waveform metrics',
        coverage=dict(full=len(rows),original_named=named,supplemental_prefix_aliases=aliases,total_records=records),
        strict_record_counts=strictCounts,strict_losses=len(strict),material_records=len(material),
        material_cases=sorted({n for n,_ in material}),clipping_count_increases=len(clipping),
        positive_delta_records=positive,reference_zero_records=zeros,primary_target_pass=bool(target),panel_regression_gates_pass=bool(gates),panel_means_pass=bool(meansPass),
        independent_fsum_mean_max_delta=delta,target_fractional_improvements=improvement,
        source_scope=dict(changed_headers=changed,other_headers_unchanged=7,core_transport_unchanged=True),
        q2=dict(baseline=q2['baseline']['records'][0],candidate=q2['candidate']['records'][0],baseline_clipping=q2['baseline']['unexpected_clipped_channel_samples'],candidate_clipping=q2['candidate']['unexpected_clipped_channel_samples']),
        all_candidate_audio_discarded=True,new_reference_calls=0)
    for p,h in freeze['pins'].items():assert sha(p)==h,p
    write(R/'AUDIT.json',audit)
    print(json.dumps(dict(all_pass=True,coverage=audit['coverage'],material=len(material),positive=len(positive),target_fractional_improvements=improvement),allow_nan=False))

if __name__=='__main__':main()
