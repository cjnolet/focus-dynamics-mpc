from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,hashlib,json,math,shutil
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    science=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    eng=read(R/'MINIMAL-ENGINEERING.json');identity=read(R/'FULLWET-BYPASS-IDENTITY.json')
    diagnostic=read(R/'PAIRED-DIAGNOSTIC.json')
    rows=[read(v['path']) for v in science['cases'].values()]
    strict=material=records=zero=before=0;positive=[];cliprows=[]
    for c in rows:
        for ix,(a,b) in enumerate(zip(c['baseline']['records'],c['candidate']['records'])):
            records+=1;before+=a['strict'];zero+=a['reference_zero_energy']
            strict+=a['strict'] and not b['strict']
            material+=any(b[k]-a[k]>max(.001,.05*a[k])+t for k,t in [('relative_rms',1e-10),('peak_error',1e-8)])
            ds={k:b[k]-a[k] for k in ['absolute_rms','relative_rms','peak_error']}
            if any(v>0. for v in ds.values()):positive.append(dict(case=c['case'],index=ix,label=a['label'],kind=a['kind'],deltas=ds))
        for t,a in c['baseline']['unexpected_clipped_channel_samples'].items():
            b=c['candidate']['unexpected_clipped_channel_samples'][t]
            if b>a:cliprows.append(dict(case=c['case'],convention=t,baseline=a,candidate=b))
    assert strict==len(science['strict_losses']) and material==len(science['material_regressions'])
    assert cliprows==science['clipping_count_increases']
    maxmean=0.
    for names,m in [(plan['panel'],panel['panel_means']),(plan['target_cases'],panel['target_means'])]:
        selected=[c for c in rows if c['case'] in names]
        for ver in ['baseline','candidate']:
            for key in ['absolute_rms','relative_rms','peak_error']:
                v=math.fsum(c[ver]['records'][0][key] for c in selected)/len(selected)
                maxmean=max(maxmean,abs(v-m[ver][key]));assert abs(v-m[ver][key])<1e-14
    dump(R/'SCALAR-AUDIT.json',dict(complete=True,standard_library_reduction=True,all_gate_counts_match=True,strict_losses=strict,material_records=material,clip_entries=len(cliprows),max_fsum_mean_difference=maxmean,no_second_DSP_or_reference_claim=True))
    dump(R/'POSITIVE-DELTAS.json',dict(complete=True,record_count=len(positive),records=positive,no_positive_deltas_omitted=True))
    partial=[dict(case=c['case'],auto=c['auto'],rate=c['rate'],baseline=c['baseline']['records'][0],candidate=c['candidate']['records'][0]) for c in diagnostic['cases'] if c['mix']==63]
    q2=next(c for c in rows if c['case']=='speed-dev-soft-combined-r96000-q2p0')
    clips=sorted(set(c['case'] for c in cliprows))
    d=dict(diagnostic_only=True,partial_mix_streams=len(partial),paired_fullwet_streams=sum(c['mix']==100 for c in diagnostic['cases']),stereo_records=sum(len(c['candidate']['records']) for c in diagnostic['cases']),partial=partial,all_fullwet_bitexact=all(c['candidate_baseline_bitexact'] for c in diagnostic['cases'] if c['mix']==100),strict_losses=sum(len(c['changes']['strict_losses']) for c in diagnostic['cases']),material_records=sum(len(c['changes']['material_regressions']) for c in diagnostic['cases']),clip_entries=sum(len(c['changes']['clipping_count_increases']) for c in diagnostic['cases']),cannot_override_panel=True)
    eligible=science['development_eligible']
    result=dict(complete=True,worker='W075',experiment_count=1,candidate_count=1,fitted_parameters=0,
        verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW' if eligible else 'REJECT_POWER_ATTENUATION_MIX',scientific_failure=not eligible,setup_failure=False,development_eligible=eligible,production_acceptance=False,
        coverage=science['coverage'],records_with_aliases=records,target_streams=len(plan['target_cases']),fixed_panel_streams=len(plan['panel']),full248_evaluated=science['full248_evaluated'],primary_target_pass=science['primary_target_pass'],panel_regression_gates_pass=science['panel_regression_gates_pass'],target_means=panel['target_means'],panel_means=panel['panel_means'],baseline_strict_records=before,strict_loss_count=strict,material_regression_count=material,clipping_increase_unique_cases=len(clips),clipping_increase_cases=clips,clipping_convention_entries=len(cliprows),invalid_cases=science['invalid_cases'],zero_reference_records_retained=zero,positive_delta_records=len(positive),failures_path=str(R/'science/RESULT.json'),engineering=eng,
        fullwet_identity=dict(all_pass=identity['all_pass'],cached_streams=len(identity['panel']),cached_samples=sum(c['channel_samples'] for c in identity['panel']),cached_bypass_streams=[c['case'] for c in identity['panel'] if c['bypass_present']],procedural_streams=len(identity['synthetic']),procedural_samples=sum(c['channel_samples'] for c in identity['synthetic']),q2_included=identity['q2_included']),
        q2_actual_mix63=dict(baseline=q2['baseline']['records'][0],candidate=q2['candidate']['records'][0],candidate_unexpected_clips=q2['candidate']['unexpected_clipped_channel_samples'],candidate_raw_sha256=q2['output_raw_sha256'],fullwet_identity_claimed=False),paired_diagnostic=d,
        new_reference_calls=0,candidate_audio_arrays_saved=0,no_FIFO_or_gainfit_or_alignment=True,only_lane_written=True,
        source_scope='Readonly E056 nominalCAPI source copy; only dynamics.hpp changed. Existing currentmain QuickMatch bank compatibility is separate and untested. No wrapper transplant or promotion claim.',
        skipped=['freshreference','native387','ARM','state/UI','hardwareCPU','listening/audibleidentity']+([] if science['full248_evaluated'] else ['conditional248: fixed panel target and/or regression gates failed']),
        limits=['Seen cached development data, no vendor architecture inference.','Zero API and input-relative first signal onset are separate from causal envelope/filter phase and hardware latency.','Independent scalar/constant-coefficient response tests do not establish arbitrary LTV stability.'],
        plan_sha256=sha(R/'PLAN-FREEZE.json'),source_patch_sha256=sha(R/'candidate.patch'),science_result_sha256=sha(R/'science/RESULT.json'),final_free_bytes=shutil.disk_usage(R).free)
    dump(R/'RESULT.json',result)
    lines=['# W075: power-domain attenuation Mix','',f"**{result['verdict']}**. One fixed power-mean candidate, no retune or fallback. Target pass: {result['primary_target_pass']}; all fixed-panel regression gates pass: {result['panel_regression_gates_pass']}.",'',
        'Internal Mix m uses the event-sample 20 ms recurrence independently from outer Bypass q (10 ms entering, 20 ms leaving), both reset at unity; initial Bypass sets q to zero. With original gain g, master=1−m+m·g and w=m·g/master. Effective bands are float(sqrt((1−w)+w·rawBand²)); the original float adjacent ratios, approximate sixth root, accepted E056 shelves and effective top-band attenuation remain. The internal output is master·wet and the final output clips input+q·(internal−input) to ±.99. Exact m1 preserves original raw floats and original output arithmetic; m0 has unity effective bands/master. This power interpolation differs from amplitude, geometric, harmonic and prior RMS-detector studies. Raw gain/detector/reduction getters are unchanged.','',
        'The equation, source/library/data hashes, case order, edge cases, error budgets and gates were frozen before outputs. The fixed panel is the same W064v2/W067 51 streams with 34 partial-Mix/Auto targets requiring at least 1% lower ABS and RR means plus nonincreasing peak. Original strict, material, per-case clip and panel/nested mean gates remain mandatory.','',
        '| Whole-stream mean | E056 | W075 |','| --- | ---: | ---: |']
    for label,m,key in [('Target ABS',panel['target_means'],'absolute_rms'),('Target RR',panel['target_means'],'relative_rms'),('Target peak',panel['target_means'],'peak_error'),('Panel ABS',panel['panel_means'],'absolute_rms'),('Panel RR',panel['panel_means'],'relative_rms'),('Panel peak',panel['panel_means'],'peak_error')]:lines.append(f"| {label} | {m['baseline'][key]:.12g} | {m['candidate'][key]:.12g} |")
    lines+=['',f"Coverage: {science['coverage']['full']} full streams, {science['coverage']['original_named']} original named records and {science['coverage']['supplemental_prefix_aliases']} supplemental aliases ({records} overlapping records). Of {before} baseline strict records, {strict} are lost; {material} material records; clipping increases in {len(clips)} cases ({len(cliprows)} convention entries); {len(science['invalid_cases'])} invalid cases. All {zero} zero-reference flags and {len(positive)} positive-delta records remain. Means never waive failures; exact lists remain in science/RESULT.json.",'',
        f"Minimal engineering passes {eng['scalar_power_oracle_rows']} independent hypot power-identity/domain rows, {eng['static_control_rows']} control rows, {eng['constant_frequency_checks']} full-numerator-vs-residual complex response checks, {eng['independent_Mix_Bypass_samples']} paired Bypass-independent internal-state updates, reset/block/zero-count/neutral-wire/finite checks and {eng['input_relative_onset_API0_cases']} input-relative onset/API0 cases. Max scalar power-oracle error {eng['max_scalar_power_error']:.3g}; max complex response error {eng['max_complex_response_error']:.3g}. Prospectively derived coefficient/denominator-conditioned roundoff budgets are retained; same-arithmetic identities stay exact. These checks validate the defined model, not vendor internals or arbitrary time-varying stability.",'',
        f"Full-wet identity passes on {len(identity['panel'])} cached streams/{sum(c['channel_samples'] for c in identity['panel'])} channel samples, including Bypass, and {len(identity['synthetic'])} procedural streams/{sum(c['channel_samples'] for c in identity['synthetic'])} samples. Canonical q2 is actual Mix63, excluded from identity: RR {q2['baseline']['records'][0]['relative_rms']:.12g}→{q2['candidate']['records'][0]['relative_rms']:.12g}, unexpected clips {q2['candidate']['unexpected_clipped_channel_samples']['0.989999']}.",'',
        'The frozen casewise diagnostics retain all eight existing Manual/Auto × Hard/Soft × 48/96 kHz Mix63 probes plus their eight paired Mix100 controls, with each complete stream and all nine named stereo windows. No new reference calls, fitting, alignment or masking.','',
        '| Partial Mix63 | E056 RR | W075 RR |','| --- | ---: | ---: |']
    for c in partial:lines.append(f"| {c['case']} | {c['baseline']['relative_rms']:.9g} | {c['candidate']['relative_rms']:.9g} |")
    lines+=['',f"All eight Mix100 controls are bit-exact; diagnostics contain {d['stereo_records']} overlapping records, {d['strict_losses']} strict losses, {d['material_records']} material records and {d['clip_entries']} clipping entries. Diagnostics cannot waive broad panel failures. Standard-library scalar gate audit agrees; fsum mean discrepancy is {maxmean:.3g}.",'',
        'Only this lane was written. No Waves load, Git/production/source/index/device change, retained candidate audio, output corpus, FIFO, gain fit, resampling or alignment occurred. Conditional full248 is run only after target and all panel gates qualify. No extended ARM/native validation follows rejection. Current-main Quick Match bank and 387-wrapper integration remain separate, with no promotion, hardware CPU, listening or audible-identity claim.']
    with (R/'REPORT.md').open('x') as f:f.write('\n'.join(lines)+'\n')
    print(result['verdict'],'strict',strict,'material',material,'clips',len(clips))
if __name__=='__main__':
    ast.parse(Path(__file__).read_text());main()
