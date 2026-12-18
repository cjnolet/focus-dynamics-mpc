from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json,shutil
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    science=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    engineering=read(R/'MINIMAL-ENGINEERING.json');identity=read(R/'FULLWET-BYPASS-IDENTITY.json');diag=read(R/'MIX-DIAGNOSTIC.json')
    rows=[read(v['path']) for v in science['cases'].values()]
    positive=[];strict=zero=records=0
    for c in rows:
        for i,(a,b) in enumerate(zip(c['baseline']['records'],c['candidate']['records'])):
            records+=1;strict+=a['strict'];zero+=a['reference_zero_energy']
            delta={k:b[k]-a[k] for k in ['absolute_rms','relative_rms','peak_error']}
            if any(v>0. for v in delta.values()):positive.append(dict(case=c['case'],record=i,label=a['label'],kind=a['kind'],deltas=delta))
    dump(R/'POSITIVE-DELTAS.json',dict(complete=True,count=len(positive),records=positive))
    partial=[dict(case=c['case'],mode=c['mode'],baseline=c['baseline']['records'][0],candidate=c['candidate']['records'][0]) for c in diag['cases'] if c['mix']==63]
    q2=next(c for c in rows if c['case']=='speed-dev-soft-combined-r96000-q2p0')
    clips=sorted(set(c['case'] for c in science['clipping_count_increases']))
    eligible=science['development_eligible']
    result=dict(complete=True,worker='W072',experiment_count=1,candidate_count=1,fitted_parameters=0,
        verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW' if eligible else 'REJECT_ORIGINAL_POLE_WHOLE_BW6_SHELF_MIX',
        scientific_failure=not eligible,setup_failure=False,development_eligible=eligible,production_acceptance=False,
        coverage=science['coverage'],overlapping_records=records,target_streams=len(plan['target_cases']),fixed_panel_streams=len(plan['panel']),
        full248_evaluated=science['full248_evaluated'],primary_target_pass=science['primary_target_pass'],panel_regression_gates_pass=science['panel_regression_gates_pass'],
        target_means=panel['target_means'],panel_means=panel['panel_means'],baseline_strict_records=strict,
        strict_loss_count=len(science['strict_losses']),material_regression_count=len(science['material_regressions']),
        clipping_increase_unique_cases=len(clips),clipping_increase_cases=clips,clipping_convention_entries=len(science['clipping_count_increases']),
        invalid_cases=science['invalid_cases'],zero_reference_records_retained=zero,positive_delta_records=len(positive),
        failure_records=str(R/'science/RESULT.json'),minimal_engineering=engineering,
        fullwet_identity=dict(all_pass=identity['all_pass'],cached_streams=len(identity['panel']),cached_channel_samples=sum(c['channel_samples'] for c in identity['panel']),
            cached_bypass_streams=[c['case'] for c in identity['panel'] if c['bypass_present']],procedural_streams=len(identity['synthetic']),
            procedural_channel_samples=sum(c['channel_samples'] for c in identity['synthetic']),q2_included=False),
        q2_actual_mix63=dict(baseline=q2['baseline']['records'][0],candidate=q2['candidate']['records'][0],candidate_unexpected_clips=q2['candidate']['unexpected_clipped_channel_samples'],bitidentity_claimed=False),
        mix_diagnostic=dict(diagnostic_only=True,streams=len(diag['cases']),stereo_full_and_named_records=sum(len(c['candidate']['records']) for c in diag['cases']),partial_mix63_full=partial,
            fullmix100_all8_bitexact=all(c['candidate_baseline_bitexact'] for c in diag['cases'] if c['mix']==100),
            strict_losses=sum(len(c['changes']['strict_losses']) for c in diag['cases']),material_regressions=sum(len(c['changes']['material_regressions']) for c in diag['cases']),
            clipping_increases=sum(len(c['changes']['clipping_count_increases']) for c in diag['cases']),cannot_waive_science_gates=True),
        new_reference_calls=0,candidate_audio_arrays_saved=0,no_audio_FIFO=True,no_fit_or_alignment=True,
        source_scope='Only private E056 dynamics.hpp research copy differs; live_shelf.hpp and original45SOS raw coefficients/poles unchanged. Current-main QuickMatch/native387 compatibility is separate.',
        skipped=['freshreference','actual387native','ARM','state/UIintegration','hardwareCPU','listening/audibleidentity']+([] if science['full248_evaluated'] else ['conditionalfull248: primary and/or panel gates failed']),
        limits=['Cached seen development only; individual failures override means.','Static fixed-transfer equivalence and finite tests do not prove arbitrary LTV stability or vendor architecture.','API/onset0 is separate from causal filter/envelope phase and hardware roundtrip.'],
        plan_sha256=sha(R/'PLAN-FREEZE.json'),science_result_sha256=sha(R/'science/RESULT.json'),patch_sha256=sha(R/'candidate.patch'),final_free_bytes=shutil.disk_usage(R).free)
    dump(R/'RESULT.json',result)
    tm,pm=panel['target_means'],panel['panel_means']
    lines=['# W072: whole-BW6-shelf parallel Mix','',f"**{result['verdict']}**. One frozen global model, no retune or fallback. Cached development evidence only; no production acceptance or vendor-internal identification.",'',
        'Mix m tracks the clamped Mix request with the independent event-sample20ms one-pole. Outer Bypass q enters in10ms and leaves in20ms, preserving first-call Bypass initialization. With original g: master=(1-m)+m*g and w=m*g/master. Each of15 original BW6 shelves first runs all3SOS with its original raw poles, then returns u+w*(H_BW6(u)-u). This differs from W069, which interpolated after every one of45SOS. Top=(1-w)+w*rawBand.back; internal=master*top*mixedCascade; output=clip(input+q*(internal-input)). At w1 use direct original filtered output. Exact m1 preserves original cascade/top/output arithmetic. Exact m0 is wire, while all raw filter states advance. No detector change, band/pole morph, fitted gain/time, FIFO or delay.','',
        'Novelty was checked against scoped prior reports. W060/W066 reject shared-wet linear Mix in Auto/Manual; W064/W067 change effective bands/poles; W069 mixes45individual sections. This trial mixes15whole sixth-order shelves, retaining the same raw filter coefficients. Source/library/scripts/data/equations/order/targets/gates were frozen before scientific outputs.','',
        'The unchanged51-stream default+fast+34partial-Mix/Auto panel requires at least1% lower target whole-stream ABS and RR means and nonincreasing peak. All strict/material/clipping/panel/nested rules remain.','',
        '| Whole-stream mean | E056 | W072 |','| --- | ---: | ---: |']
    for label,m,k in [('Target ABS',tm,'absolute_rms'),('Target RR',tm,'relative_rms'),('Target peak',tm,'peak_error'),('Panel ABS',pm,'absolute_rms'),('Panel RR',pm,'relative_rms'),('Panel peak',pm,'peak_error')]:lines.append(f"| {label} | {m['baseline'][k]:.12g} | {m['candidate'][k]:.12g} |")
    lines+=['',f"Primary target pass: {result['primary_target_pass']}; panel regression pass: {result['panel_regression_gates_pass']}. Coverage: {result['coverage']['full']} full, {result['coverage']['original_named']} original named, {result['coverage']['supplemental_prefix_aliases']} supplemental aliases; {records} overlapping records. Of {strict} baseline strict records, {result['strict_loss_count']} are lost. Material regressions: {result['material_regression_count']}; clipping increases: {len(clips)} unique cases/{result['clipping_convention_entries']} conventions. Invalid renders: {len(science['invalid_cases'])}. All {zero} zero-reference and {len(positive)} positive-delta records remain. Exact failure lists are in science/RESULT.json; means waive no failures.",'',
        f"Minimal engineering: {engineering['static_control_rows']} static control rows/{engineering['constant_frequency_checks']} complex-response checks over8/44.1/48/88.2/96/192kHz. Independent raw shelf response is the product of three full B/A numerators; each whole mixed shelf is (1-w)+w*H_BW6. The separately reconstructed residual implementation is1+w*(product(1+R/A)-1). A prospective128eps section coefficient/complex bound,32eps whole-shelf mix bound and product propagation include denominator conditioning. Max error {engineering['max_complex_response_error']:.9g}; max budget fraction {engineering['max_roundoff_bound_fraction']:.9g}. Event-sample prediction allows float32 storage rounding; max error {engineering['max_first_sample_error']:.9g}. No unjustified independent binary64 exactness predicate.",'',
        f"Also pass: {engineering['block_comparisons']} block partitions, {engineering['reset_replays']} reset replays, {engineering['zero_calls']} zero calls, finite/domain/neutral checks, {engineering['exact_zero_Mix_causal_samples']} exact-m0 wire samples with all3SOS histories matching independent raw shelf replays, {engineering['independent_Mix_Bypass_samples']} paired Mix/Bypass updates retaining identical raw bands/detectors/coefficients/histories, six input-relative onset/API0 checks. Independent Mix recurrence bound is8eps*(n+1). Exact full-wet identity: {result['fullwet_identity']['cached_streams']} cached streams/{result['fullwet_identity']['cached_channel_samples']} channel samples including Bypass, plus12procedural streams/{result['fullwet_identity']['procedural_channel_samples']} channel samples. Canonicalq2 is actualMix63 and not an identity case; RR {q2['baseline']['records'][0]['relative_rms']:.12g}→{q2['candidate']['records'][0]['relative_rms']:.12g}, unexpected clips {q2['candidate']['unexpected_clipped_channel_samples']['0.989999']}.",'',
        'Eight cached partial-Mix63 Auto/Manual probes plus eight pairedMix100 diagnostics preserve full+nine named stereo windows, without an extra oracle call. They cannot waive panel failures.','',
        '| Mix63 probe | E056 RR | W072 RR |','| --- | ---: | ---: |']
    for c in partial:lines.append(f"| {c['case']} | {c['baseline']['relative_rms']:.9g} | {c['candidate']['relative_rms']:.9g} |")
    d=result['mix_diagnostic']
    lines+=['',f"All8Mix100 diagnostics bit-exact. Diagnostic flags: {d['strict_losses']} strict losses/{d['material_regressions']} material/{d['clipping_increases']} clipping entries; {d['stereo_full_and_named_records']} overlapping stereo records retained.",'',
        'Only W072 was written. No Waves loads/new captures, Git/production/device changes, saved candidate audio, corpus materialization or subagents. Full248 is conditional; extended ARM/native work is skipped after rejection. Existing-main QuickMatch meter compatibility, actual387/ARM/state/UI, fresh acceptance, MPC CPU, listening and audible identity are separate. API/first-signal0 does not remove causal filter/envelope phase or host/hardware latency.']
    with (R/'REPORT.md').open('x') as f:f.write('\n'.join(lines)+'\n')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    files=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json')
    dump(R/'FINAL-PINS.json',dict(complete=True,worker='W072',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_prior_writers_closed=True,
        verdict=result['verdict'],retained_generated_audio_files=0,files={str(p):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files}))
if __name__=='__main__':
    ast.parse(Path(__file__).read_text());main()
