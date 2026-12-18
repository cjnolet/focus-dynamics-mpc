from pathlib import Path
import sys
sys.dont_write_bytecode = True
import collections, datetime, hashlib, json, math
R=Path(__file__).resolve().parent
ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
read,sha,dump=C.read,C.sha,C.dump

def audited_compare(row):
    strict=[];material=[];clip=[]
    old,new=row['baseline'],row['candidate'];name=row['case']
    assert len(old['records'])==len(new['records'])
    for i,(a,z) in enumerate(zip(old['records'],new['records'])):
        for k in ['kind','label','bounds','quantity','reference_zero_energy','relative_rms_defined','relative_rms_denominator','relative_rms_denominator_floored']:
            assert a.get(k)==z.get(k),(name,i,k)
        assert a['strict']==(a['relative_rms']<=1e-4 and a['peak_error']<=1e-4)
        assert z['strict']==(z['relative_rms']<=1e-4 and z['peak_error']<=1e-4)
        if a['strict'] and not z['strict']:strict.append(i)
        if any(z[k]-a[k]>max(.001,.05*a[k])+tol for k,tol in [('relative_rms',1e-10),('peak_error',1e-8)]):material.append(i)
    for k,a in old['unexpected_clipped_channel_samples'].items():
        if new['unexpected_clipped_channel_samples'][k]>a:clip.append(k)
    checks=row['checks']
    assert strict==[v['record'] for v in checks['strict_losses']]
    assert material==[v['record'] for v in checks['material_regressions']]
    assert clip==[v['convention'] for v in checks['clipping_count_increases']]
    return strict,material,clip

def main():
    plan=read(R/'PLAN-FREEZE.json');measured=read(R/'MEASURED-RESULT.json');train=read(R/'TRAINING-RESULT.json')
    for frozen in [plan,read(R/'CANDIDATE-FREEZE.json')]:
        for p,h in frozen['pins'].items():assert sha(p)==h,p
    minimal=read(R/'MINIMAL-ENGINEERING.json');assert minimal['all_pass']
    traces=[];maxmean=0.;total_rows=0
    for t in plan['optimizer']['trials']:
        result=read(Path(t['folder'])/'TRAINING.json');rows=result['cases'];total_rows+=len(rows)
        s=[];m=[];c=[]
        for row in rows.values():
            a,b,d=audited_compare(row);s+=a;m+=b;c+=d
        means={v:{k:math.fsum(row[v]['records'][0][k] for row in rows.values())/len(rows) for k in ['absolute_rms','relative_rms','peak_error']} for v in ['baseline','candidate']}
        maxmean=max(maxmean,max(abs(means[v][k]-result['primary_means'][v][k]) for v in means for k in means[v]))
        mp=all(means['candidate'][k]<=means['baseline'][k]+tol for k,tol in [('absolute_rms',1e-10),('relative_rms',1e-10),('peak_error',1e-8)])
        assert mp==result['primary_means_pass']
        feasible=not(s or m or c) and mp;assert feasible==result['feasible']
        objective=math.fsum(row['error_energy']/row['reference_energy'] for row in rows.values())/6
        assert objective==result['objective']
        traces.append(dict(trial=t['trial'],alpha=t['alpha'],objective=objective,feasible=feasible,strict_records=len(s),material_records=len(m),clip_increases=len(c),primary_means_pass=mp))
    best=min([t for t in traces if t['feasible']],key=lambda t:(t['objective'],t['trial']))
    assert best['trial']==train['selected_trial']==measured['selected_trial']
    rows={}
    for folder in ['reserved/cases','full248/cases']:
        if (R/folder).exists():
            for p in (R/folder).glob('*.json'):
                row=read(p);assert row['case'] not in rows;audited_compare(row);rows[row['case']]=row
    positive=[];zero=[];strict_old=0;strict_new=0
    for n,row in rows.items():
        for i,(a,z) in enumerate(zip(row['baseline']['records'],row['candidate']['records'])):
            strict_old+=a['strict'];strict_new+=z['strict']
            delta={k:z[k]-a[k] for k in ['absolute_rms','relative_rms','peak_error'] if z[k]>a[k]}
            if delta:positive.append(dict(case=n,record=i,label=a['label'],kind=a['kind'],bounds=a['bounds'],quantity=a['quantity'],deltas=delta))
            if a['reference_zero_energy']:zero.append(dict(case=n,record=i,label=a['label'],bounds=a['bounds'],quantity=a['quantity']))
    base=C.SOURCE/'include/focus';candidate=R/'candidate/include/focus'
    unchanged=[]
    for p in base.glob('*.hpp'):
        if p.name!='dynamics.hpp':assert sha(p)==sha(candidate/p.name);unchanged.append(p.name)
    text=(candidate/'dynamics.hpp').read_text();original=(base/'dynamics.hpp').read_text()
    w045=(ROOT/'W045-detector-envelope-ripple-filter/candidate/include/focus/dynamics.hpp').read_text()
    from run import COEFFICIENT
    expected=original if best['trial']==0 else w045
    if best['trial'] not in [0,16]:expected=expected.replace(COEFFICIENT,COEFFICIENT.replace('/double(sr)','/(double(sr)*'+format(best['alpha'],'.17g')+')'))
    assert text==expected
    science=measured['science'];q2=rows.get('speed-dev-soft-combined-r96000-q2p0')
    audit=dict(complete=True,all_pass=True,scope='Same-worker scalar/source audit; not an independent waveform rerender or second reviewer.',
        training_trials=traces,training_stream_renders=total_rows,earliest_feasible_argmin=best,scientific_records_audited=sum(len(row['candidate']['records']) for row in rows.values()),
        source_exact_declared_model=True,unchanged_other_headers=unchanged,raw_getter_unchanged='detectorEnvelopes() const noexcept {return energy;}' in text,
        positive_delta_records=positive,zero_reference_records=zero,strict_baseline_count=strict_old,strict_candidate_count=strict_new,independent_fsum_mean_max_delta=maxmean)
    dump(R/'AUDIT.json',audit)
    result=measured|dict(baseline_commit=plan['baseline_commit'],outcome_type='COMPLETED_DEVELOPMENT_QUALIFIER' if measured['development_eligible'] else 'COMPLETED_SCIENTIFIC_REJECTION',
        training_evaluations=17,training_feasible_trials=train['feasible_trials'],baseline_training_objective=train['baseline_objective'],
        training_fractional_objective_reduction=1.-best['objective']/train['baseline_objective'],reserved_coverage=read(R/'reserved/RESULT.json')['coverage'] if measured['reserved_evaluated'] else None,
        scalar_source_audit_pass=True,source_scope=dict(changed_headers=['dynamics.hpp'] if best['trial'] else [],unchanged_headers=unchanged),
        positive_delta_records=len(positive),zero_reference_records=len(zero),strict_counts=dict(baseline=strict_old,candidate=strict_new),
        minimal_engineering=dict(all_pass=True,strengths=17,rates=[8000,44100,48000,88200,96000,192000],
            coefficient_checks=sum(v['coefficient_checks'] for v in minimal['all17']),recurrence_checks=sum(v['recurrence_checks'] for v in minimal['all17']),
            direct_law_checks=sum(v['direct_law_checks'] for v in minimal['all17']),raw_getter_checks=sum(v['raw_getter_checks'] for v in minimal['all17']),alpha0_procedural_bitexact=True,
            alpha0_exact_E056_source_library=True,alpha1_exact_W045_source_library=True),
        q2=None if q2 is None else dict(baseline=q2['baseline']['records'][0],candidate=q2['candidate']['records'][0],baseline_clipping=q2['baseline']['unexpected_clipped_channel_samples'],candidate_clipping=q2['candidate']['unexpected_clipped_channel_samples']),
        true_acceptance=False,limits=['Seen cached development calibration and validation; no fresh references.',
            'No actual387/native/ARM/state/UI/hardwareCPU/listening/ABX/audible-identity acceptance.',
            'API0 and impulse onset do not establish unchanged causal-envelope phase or hardware roundtrip latency.',
            'No vendor-architecture claim; means never waive specific vetoes.'],
        pins=dict(plan_sha256=sha(R/'PLAN-FREEZE.json'),candidate_freeze_sha256=sha(R/'CANDIDATE-FREEZE.json'),candidate_library_sha256=sha(R/'candidate/libcandidate.dylib'),
            candidate_header_sha256=sha(candidate/'dynamics.hpp'),patch_sha256=sha(R/'candidate.patch'),audit_sha256=sha(R/'AUDIT.json')))
    dump(R/'RESULT.json',result)
    table='\n'.join('| '+str(t['trial'])+' | '+str(t['alpha'])+' | '+format(t['objective'],'.12g')+' | '+str(t['feasible'])+' | '+str(t['material_records'])+' |' for t in traces)
    tm=science['target_means'] if science else None
    target_summary='No reserved output was rendered because the baseline won.' if tm is None else ('Reserved fast44.1/96 means ABS '+format(tm['baseline']['absolute_rms'],'.12g')+' → '+format(tm['candidate']['absolute_rms'],'.12g')+', RR '+format(tm['baseline']['relative_rms'],'.12g')+' → '+format(tm['candidate']['relative_rms'],'.12g')+', peak '+format(tm['baseline']['peak_error'],'.12g')+' → '+format(tm['candidate']['peak_error'],'.12g')+'. Target passes: '+str(science['primary_target_pass'])+'.')
    veto_summary='' if science is None else ('Final scientific coverage: '+str(science['coverage'])+'. Strict losses '+str(len(science['strict_losses']))+', material records '+str(len(science['material_regressions']))+', increased clipping counts '+str(len(science['clipping_count_increases']))+'. Regression gates pass: '+str(science['regression_gates_pass'])+'. All original failures/aliases remain in scalar JSON.')
    report=f'''# W047 — constrained ripple-filter strength

**{result['verdict']}**. The single fixed 17-point calibration selects alpha={best['alpha']} (trial {best['trial']}) as the earliest feasible objective minimum. Training full-relative-MSE objective changes {train['baseline_objective']:.12g} to {best['objective']:.12g} ({100*result['training_fractional_objective_reduction']:.6f}% lower). This is one experiment, not17workers.

The global model scales W045's energy postfilter time constant to `tau=alpha/(2*pi*bandcenter)`. For alpha>0, `c=1-exp(-2*pi*f/(sr*alpha))`, followed by `z+=(energy-z)*c`; only hard/soft/reciprocal gain-law energy terms use z. The original asymmetric raw energy update and getter remain unchanged. Alpha0 is the exact original E056 source/library with an explicit original path; alpha1 is the exact W045 source/library. The other seven headers, transport, controls, UI, state and native wrapper are unchanged. There is no audio FIFO, control staging, post-gain smoother or new process allocation.

Before scientific outputs, the complete grid alpha=j/16 for j0..16, six training streams, objective, constraints, reserved17, target, code/binaries/data pins and extension policy were frozen. Training uses W025's original four streams plus Hard88.2 onset and case08 strong-limiting/Mix/Output. Each trial is infeasible if any original training strict/material/clipping/primary-mean gate fails. Selection uses the earliest feasible objective argmin; no retune, refinement or heldout fallback occurred.

| Trial | Alpha | Equal-case full relative MSE | Feasible | Material records |
| --- | --- | --- | --- | --- |
{table}

{target_summary}

{veto_summary}

Full248 evaluated: {measured['full248_evaluated']}. Full engineering evaluated: {measured['engineering_all_pass'] is not None}; all pass: {measured['engineering_all_pass']}. Development eligible: {measured['development_eligible']}. True acceptance: false. Conditional work was performed only after the exact selected candidate was frozen and the prospective panel/target qualified; otherwise it remains untested.

Minimal engineering passed for all17 strengths at8/44.1/48/88.2/96/192kHz before training: independent expm1 coefficient and affine recurrence checks, finite convex/nonnegative domain, unchanged raw getter, direct original gain-law/float-cast checks, zero reset and neutral/active impulse/API0. Alpha0's original source/library and six-rate procedural CAPI outputs are bit-exact; alpha1 reuses W045 exactly. These checks measure input/output first nonzero sample17 and API0, independently of the causal envelope's attenuation timing. They do not establish native or hardware roundtrip latency.

The same-worker scalar/source audit independently reconstructs every saved strict/material/clipping decision, full-relative-MSE objective and feasible argmin, with math.fsum primary means (maximum difference {maxmean:.6g}). It retains {len(positive)} positive-delta and {len(zero)} zero-reference validation records, and checks all original denominator/undefined metadata. This audit is not a second reviewer or an independent waveform rerender.

One case at a time was rendered in memory and discarded after scalar scoring. No audio/dense-array files, new reference calls, Waves loads, Git actions, production/worktree edits, deployment or device actions occurred. Cached data is seen development; fresh references, actual387/native/ARM/state/UI, hardwareCPU and listening acceptance remain separate. Aggregate gains do not establish audible identity or vendor architecture. Plan SHA256 `{sha(R/'PLAN-FREEZE.json')}`. `RESULT.json`, per-trial training JSON and reserved/full scalar reports retain the complete result. Final pins are sealed after run writers close.
'''
    with (R/'REPORT.md').open('x') as f:f.write(report)
    files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
    dump(R/'FINAL-PINS.json',dict(complete=True,worker='W047',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_run_writers_closed=True,source_input_pins_reverified=True,files=files,output_audio_files=0))

if __name__=='__main__':main()
