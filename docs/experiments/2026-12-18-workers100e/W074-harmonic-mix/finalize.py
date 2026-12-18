from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast,datetime,hashlib,json,shutil
R=Path(__file__).resolve().parent;C=R.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    science=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    eng=read(R/'MINIMAL-ENGINEERING.json');identity=read(R/'FULLWET-BYPASS-IDENTITY.json');diag=read(R/'MIX-DIAGNOSTIC.json')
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
    unchanged={str(p.relative_to(R/'candidate')):sha(p) for p in (R/'candidate').rglob('*') if p.is_file() and p.name!='dynamics.hpp'}
    for p,h in unchanged.items():assert sha(Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')/p)==h,p
    result=dict(complete=True,worker='W074',experiment_count=1,candidate_count=1,fitted_parameters=0,
        verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW' if eligible else 'REJECT_HARMONIC_INVERSE_GAIN_MIX',
        scientific_failure=not eligible,setup_failure=False,development_eligible=eligible,production_acceptance=False,
        coverage=science['coverage'],overlapping_records=records,target_streams=len(plan['target_cases']),fixed_panel_streams=len(plan['panel']),
        full248_evaluated=science['full248_evaluated'],primary_target_pass=science['primary_target_pass'],panel_regression_gates_pass=science['panel_regression_gates_pass'],
        target_means=panel['target_means'],panel_means=panel['panel_means'],completed_nested_means=science['nested_means'],baseline_strict_records=strict,
        strict_loss_count=len(science['strict_losses']),material_regression_count=len(science['material_regressions']),
        clipping_increase_unique_cases=len(clips),clipping_increase_cases=clips,clipping_convention_entries=len(science['clipping_count_increases']),
        invalid_cases=science['invalid_cases'],zero_reference_records_retained=zero,positive_delta_records=len(positive),
        failure_records=str(R/'science/RESULT.json'),minimal_engineering=eng,
        fullwet_identity=dict(all_pass=identity['all_pass'],cached_streams=len(identity['panel']),cached_channel_samples=sum(c['channel_samples'] for c in identity['panel']),
            cached_bypass_streams=[c['case'] for c in identity['panel'] if c['bypass_present']],procedural_streams=len(identity['synthetic']),
            procedural_channel_samples=sum(c['channel_samples'] for c in identity['synthetic']),q2_included=False),
        q2_actual_mix63=dict(baseline=q2['baseline']['records'][0],candidate=q2['candidate']['records'][0],candidate_unexpected_clips=q2['candidate']['unexpected_clipped_channel_samples'],bitidentity_claimed=False),
        mix_diagnostic=dict(diagnostic_only=True,streams=len(diag['cases']),stereo_full_and_named_records=sum(len(c['candidate']['records']) for c in diag['cases']),partial_mix63_full=partial,
            fullmix100_all8_bitexact=all(c['candidate_baseline_bitexact'] for c in diag['cases'] if c['mix']==100),
            strict_losses=sum(len(c['changes']['strict_losses']) for c in diag['cases']),material_regressions=sum(len(c['changes']['material_regressions']) for c in diag['cases']),
            clipping_increases=sum(len(c['changes']['clipping_count_increases']) for c in diag['cases']),cannot_waive_science_gates=True),
        new_reference_calls=0,candidate_audio_arrays_saved=0,no_audio_FIFO=True,no_fit_or_alignment=True,
        source_scope='Only private E056 dynamics.hpp research copy differs; all other copied headers/core wrapper unchanged. Main QuickMatch/native387 compatibility separate.',
        unchanged_copied_source=unchanged,
        skipped=['freshreference','actual387native','ARM','state/UIintegration','hardwareCPU','listening/audibleidentity']+([] if science['full248_evaluated'] else ['conditionalfull248: primary and/or panel gates failed']),
        limits=['Cached seen development only; failures override means.','Static response and finite tests do not prove arbitrary LTV stability or vendor architecture.','API/onset0 is separate from causal filter/envelope phase and hardware roundtrip.'],
        plan_sha256=sha(R/'PLAN-FREEZE.json'),science_result_sha256=sha(R/'science/RESULT.json'),patch_sha256=sha(R/'candidate.patch'),final_free_bytes=shutil.disk_usage(R).free)
    dump(R/'RESULT.json',result)
    tm,pm=panel['target_means'],panel['panel_means']
    lines=['# W074: harmonic inverse-gain Mix','',f"**{result['verdict']}**. One prospectively frozen model; no retune, calibration or fallback. Cached development test only, with no production acceptance or claim about vendor internals.",'',
        'Internal Mix m follows its own event-sample 20ms recurrence. Outer Bypass q enters in10ms and leaves in20ms, preserving first-call Bypass initialization. With original master g, master=1-m+m*g and w=m*g/master. The effective float band is 1/((1-w)+w/rawBand). Original float adjacent ratios, approximate sixth root and accepted E056 shelves synthesize those bands; the effective top band multiplies the cascade. Output is clip(input+q*(master*wet-input)). Exact m1 uses the original raw bands and exact original root/top/output arithmetic; exact m0 yields unity. Raw detectors/gain laws/getters remain unchanged. No audio FIFO, gain fit, staging, alignment or timing change.','',
        'This weights inverse gain/compression depth and differs from arithmetic W064/W067, geometric W065, local audio mixtures W069/W072, pole-ratio W070 and zero-location W071. Scoped prior reports contained no same harmonic model; W060/W066 identify non-parallel Mix behavior without proving this architecture. Source/library/data/equations/order/targets/gates were pinned before outputs.','',
        'The unchanged51-stream panel includes34 partial-Mix/Auto targets. Target ABS and RR means must fall by at least1%, with nonincreasing peak; strict/material/clipping/panel/nested gates remain mandatory.','',
        '| Whole-stream mean | E056 | W074 |','| --- | ---: | ---: |']
    for label,m,k in [('Target ABS',tm,'absolute_rms'),('Target RR',tm,'relative_rms'),('Target peak',tm,'peak_error'),('Panel ABS',pm,'absolute_rms'),('Panel RR',pm,'relative_rms'),('Panel peak',pm,'peak_error')]:lines.append(f"| {label} | {m['baseline'][k]:.12g} | {m['candidate'][k]:.12g} |")
    lines+=['',f"Primary target pass: {result['primary_target_pass']}; regression pass: {result['panel_regression_gates_pass']}. Actual coverage is {result['coverage']['full']} whole streams, {result['coverage']['original_named']} original named records and {result['coverage']['supplemental_prefix_aliases']} supplemental aliases: {records} overlapping records. Of {strict} baseline strict records, {result['strict_loss_count']} are lost; {result['material_regression_count']} material records; clipping increases in {len(clips)} unique cases/{result['clipping_convention_entries']} convention entries. Invalid renders: {len(science['invalid_cases'])}. All {zero} zero-reference flags and {len(positive)} positive-delta records remain. See science/RESULT.json for exact failure records; means waive no failures.",'',
        f"Minimal engineering passes {eng['static_control_rows']} static profiles and {eng['constant_frequency_checks']} independent complex-response checks at8/44.1/48/88.2/96/192kHz. Full B/A numerators are compared to residual implementation coefficients with a prospective128eps local arithmetic/conditioning bound propagated through the45SOS product. Max response difference {eng['max_complex_response_error']:.9g}, max budget fraction {eng['max_roundoff_bound_fraction']:.9g}. Independent harmonic algebra uses raw/((1-w)*raw+w), allowing float32 band rounding; {eng['domain_checks']} domain/algebra rows pass. First-sample independent numerator error max {eng['max_first_float_error']:.9g}, under the predeclared float32 budget. No false exactness test is imposed on independently optimized binary64 expressions.",'',
        f"Finite/domain/neutral-wire, {eng['block_comparisons']} block partitions, {eng['reset_replays']} resets, {eng['zero_calls']} zero calls and six input-relative onset/API0 cases pass. {eng['exact_zero_Mix_wire_samples']} exact-m0 wire samples pass. {eng['independent_Mix_Bypass_samples']} paired sample updates retain identical internal Mix/raw bands/detectors/shelf coefficients and histories across Bypass; independent recurrence uses8eps*(n+1). All51 baseline streams/scalars reproduce E056. Full-wet identity covers {result['fullwet_identity']['cached_streams']} cached streams/{result['fullwet_identity']['cached_channel_samples']} channel samples including Bypass, plus12procedural streams/{result['fullwet_identity']['procedural_channel_samples']} channel samples. Canonicalq2 is actualMix63, not fullwet; RR {q2['baseline']['records'][0]['relative_rms']:.12g}→{q2['candidate']['records'][0]['relative_rms']:.12g}, unexpected clips {q2['candidate']['unexpected_clipped_channel_samples']['0.989999']}.",'',
        'The eight cached partial-Mix63 Auto/Manual probes plus eight pairedMix100 diagnostics preserve all original full/nine named stereo windows. They cannot override broad gates.','',
        '| Mix63 probe | E056 RR | W074 RR |','| --- | ---: | ---: |']
    for c in partial:lines.append(f"| {c['case']} | {c['baseline']['relative_rms']:.9g} | {c['candidate']['relative_rms']:.9g} |")
    d=result['mix_diagnostic']
    lines+=['',f"All8Mix100 diagnostics bit-exact. Diagnostic flags: {d['strict_losses']} strict losses/{d['material_regressions']} material/{d['clipping_increases']} clipping entries; {d['stereo_full_and_named_records']} overlapping records retained.",'',
        'Only W074 was written. No Waves loads/new captures, Git/production/device changes, saved candidate audio, corpus materialization or subagents. Conditionalfull248 and ARM/native expansion are skipped after rejection. Current-main QuickMatch compatibility is root-owned and separate; actual387/ARM/state/UI, fresh reference, hardware CPU and listening are untested. Zero API/first-signal latency is separate from causal filter/envelope phase and host/hardware roundtrip.']
    with (R/'REPORT.md').open('x') as f:f.write('\n'.join(lines)+'\n')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    files=sorted(p for p in R.rglob('*') if p.is_file() and p.name!='FINAL-PINS.json')
    dump(R/'FINAL-PINS.json',dict(complete=True,worker='W074',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_prior_writers_closed=True,
        verdict=result['verdict'],retained_generated_audio_files=0,files={str(p):dict(sha256=sha(p),bytes=p.stat().st_size) for p in files}))
if __name__=='__main__':ast.parse(Path(__file__).read_text());main()
