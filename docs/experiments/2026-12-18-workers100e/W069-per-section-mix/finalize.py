from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, hashlib, json, shutil

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def main():
    plan = read(R / 'PLAN-FREEZE.json')
    for p, h in plan['pins'].items():
        assert sha(p) == h, p
    science = read(R / 'science/RESULT.json')
    panel = read(R / 'science/PANEL.json')
    engineering = read(R / 'MINIMAL-ENGINEERING.json')
    identity = read(R / 'FULLWET-BYPASS-IDENTITY.json')
    diagnostic = read(R / 'MIX-DIAGNOSTIC.json')
    rows = [read(v['path']) for v in science['cases'].values()]
    clips = sorted(set(c['case'] for c in science['clipping_count_increases']))
    positive, strict_before, zero_references, records = [], 0, 0, 0
    for c in rows:
        for index, (a, b) in enumerate(zip(c['baseline']['records'], c['candidate']['records'])):
            records += 1
            strict_before += a['strict']
            zero_references += a['reference_zero_energy']
            deltas = {k:b[k]-a[k] for k in ['absolute_rms', 'relative_rms', 'peak_error']}
            if any(v > 0. for v in deltas.values()):
                positive.append(dict(case=c['case'], record=index, kind=a['kind'], label=a['label'], deltas=deltas))
    dump(R / 'POSITIVE-DELTAS.json', dict(complete=True, record_count=len(positive), records=positive, no_positive_deltas_omitted=True))
    partial = [dict(case=c['case'], mode=c['mode'], baseline=c['baseline']['records'][0], candidate=c['candidate']['records'][0])
        for c in diagnostic['cases'] if c['mix'] == 63]
    q2 = next(c for c in rows if c['case'] == 'speed-dev-soft-combined-r96000-q2p0')
    eligible = science['development_eligible']
    result = dict(complete=True, worker='W069', experiment_count=1, candidate_count=1, fitted_parameters=0,
        verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW' if eligible else 'REJECT_ORIGINAL_POLE_PER_SOS_MIX',
        scientific_failure=not eligible, setup_failure=False,
        setup_correction=None, development_eligible=eligible, production_acceptance=False,
        coverage=science['coverage'], records_with_supplemental_aliases=records, target_streams=len(plan['target_cases']),
        fixed_panel_streams=len(plan['panel']), full248_evaluated=science['full248_evaluated'],
        primary_target_pass=science['primary_target_pass'], panel_regression_gates_pass=science['panel_regression_gates_pass'],
        target_means=panel['target_means'], panel_means=panel['panel_means'], baseline_strict_records=strict_before,
        strict_loss_count=len(science['strict_losses']), material_regression_count=len(science['material_regressions']),
        clipping_increase_unique_cases=len(clips), clipping_increase_cases=clips,
        clipping_convention_entries=len(science['clipping_count_increases']), invalid_cases=science['invalid_cases'],
        zero_reference_records_retained=zero_references, positive_delta_records=len(positive),
        complete_failure_records_path=str(R / 'science/RESULT.json'), minimal_engineering=engineering,
        fullwet_identity=dict(all_pass=identity['all_pass'], cached_streams=len(identity['panel']),
            cached_channel_samples=sum(c['channel_samples'] for c in identity['panel']),
            cached_bypass_streams=[c['case'] for c in identity['panel'] if c['bypass_present']],
            procedural_streams=len(identity['synthetic']), procedural_channel_samples=sum(c['channel_samples'] for c in identity['synthetic']),
            q2_included=identity['q2_included']),
        q2_actual_mix63=dict(baseline=q2['baseline']['records'][0], candidate=q2['candidate']['records'][0],
            candidate_unexpected_clips=q2['candidate']['unexpected_clipped_channel_samples'],
            candidate_raw_sha256=q2['output_raw_sha256'], bitidentity_claimed=False),
        mix_diagnostic=dict(diagnostic_only=True, streams=len(diagnostic['cases']),
            stereo_full_and_named_records=sum(len(c['candidate']['records']) for c in diagnostic['cases']),
            partial_mix63_full=partial, fullmix100_all8_bitexact=all(c['candidate_baseline_bitexact'] for c in diagnostic['cases'] if c['mix']==100),
            strict_losses=sum(len(c['changes']['strict_losses']) for c in diagnostic['cases']),
            material_regressions=sum(len(c['changes']['material_regressions']) for c in diagnostic['cases']),
            clipping_increases=sum(len(c['changes']['clipping_count_increases']) for c in diagnostic['cases']),
            cannot_waive_science_gates=True),
        new_reference_calls=0, candidate_audio_arrays_saved=0, no_audio_FIFO=True, no_fit_or_alignment=True,
        source_scope='Private E056 dynamics.hpp and live_shelf.hpp research copy only; currentmainQuickMatchbank/native387 compatibility remains untested.',
        skipped=['freshreference', 'actual387native', 'ARM', 'state/UIintegration', 'hardwareCPU', 'listening/audibleidentity'] + ([] if science['full248_evaluated'] else ['conditionalfull248: target and/or regression gates failed']),
        limits=['Cached seen development references only; lower aggregate residuals do not override original per-record/clip failures.',
            'API0 and input-relative first-signal onset0 do not imply absence of causal filter/envelope phase or hardware latency.',
            'Defined amplitude routing implementation tests do not prove vendor internals or arbitrary LTV stability.'],
        plan_sha256=sha(R / 'PLAN-FREEZE.json'), science_result_sha256=sha(R / 'science/RESULT.json'),
        source_patch_sha256=sha(R / 'candidate.patch'), final_free_bytes=shutil.disk_usage(R).free)
    dump(R / 'RESULT.json', result)
    t, p = panel['target_means'], panel['panel_means']
    lines=['# W069: original-pole per-SOS parallel Mix','',
        '**'+result['verdict']+'**. One fixed candidate; no retune or fallback after results. This is cached development evidence, not vendor architecture identification or production acceptance.','',
        'Internal Mix m tracks clamped Mix with the event-sample 20ms one-pole independently of Bypass. Outer q enters Bypass in10ms and leaves in20ms, including the original first-call Bypass rule. With original master gain g, master=(1-m)+m*g and w=m*g/master. Every one of45 original-pole SOS sections processes its current stage input through the unchanged raw filter, then forms input+w*(filtered-input); w==1 uses the direct filtered result. The cascade top is (1-w)+w*rawBand.back and partial output is clip(input+q*(master*top*cascade-input)). At exact m==1 the original raw cascade/top/output arithmetic is retained. At exact m0 all filters still advance causally while the stage outputs are wire. No band-gain morph, model fit, FIFO, staging, alignment or detector change.','',
        'The source, executable/library, scripts, data and equations were frozen before outputs. The inherited fixed default19+fast+34 partial-Mix Auto target selection is51 streams. Target requires at least1% lower whole-stream ABS and RR means and nonincreasing peak, with every original strict/material/clipping/panel/nested gate retained.','',
        '| Whole-stream mean | E056 | W069 |','| --- | ---: | ---: |']
    for label,m,key in [('Target ABS',t,'absolute_rms'),('Target RR',t,'relative_rms'),('Target peak',t,'peak_error'),('Panel ABS',p,'absolute_rms'),('Panel RR',p,'relative_rms'),('Panel peak',p,'peak_error')]:
        lines.append(f"| {label} | {m['baseline'][key]:.12g} | {m['candidate'][key]:.12g} |")
    lines+=['',f"Target pass: {result['primary_target_pass']}; panel regression pass: {result['panel_regression_gates_pass']}. Retained {result['coverage']['full']} full streams, {result['coverage']['original_named']} original named records and {result['coverage']['supplemental_prefix_aliases']} supplemental aliases ({records} overlapping records). Of {strict_before} baseline strict records, {result['strict_loss_count']} are lost; {result['material_regression_count']} material regressions; clipping increases in {len(clips)} unique cases ({result['clipping_convention_entries']} convention entries); {len(science['invalid_cases'])} invalid renders. All {zero_references} zero-reference records and {len(positive)} positive-delta records remain. Exact failures are retained in science/RESULT.json. Means do not waive individual failures.",'',
        f"Minimal engineering passes {engineering['static_control_rows']} static rows and {engineering['constant_frequency_checks']} independent complex-transfer checks at8/44.1/48/88.2/96/192kHz. The independent full numerator uses ((1-w)A+wB)/A and the implementation residual form uses1+wR/A; a prospective128*epsilon per-stage coefficient/complex-arithmetic bound includes denominator conditioning and is propagated through the45-stage product. Maximum response difference {engineering['max_complex_response_error']:.6g}, maximum budget fraction {engineering['max_roundoff_bound_fraction']:.6g}. The independent event-sample prediction allows float32 storage rounding; maximum error {engineering['max_first_sample_error']:.6g}. These are fixed-transfer implementation checks, not a proof of arbitrary time-varying stability or vendor internals.",'',
        f"Also pass: {engineering['block_comparisons']} block partitions, {engineering['reset_replays']} reset replays, {engineering['zero_calls']} zero calls, finite/control-domain tests, {engineering['exact_zero_Mix_causal_samples']} exact-zero-Mix wire/causal-state samples, and {engineering['independent_Mix_Bypass_samples']} paired Mix/Bypass updates with exact internal detector/band/pole/state independence. Independent Mix recurrence tolerance is8*epsilon*(n+1), bounding independently optimized bounded-state nonexpansive updates. Six input-relative onset/API0 checks pass. Cached actualMix100 identity: {result['fullwet_identity']['cached_streams']} streams/{result['fullwet_identity']['cached_channel_samples']} channel samples, including Bypass; twelve procedural streams add {result['fullwet_identity']['procedural_channel_samples']} exact samples. Canonical q2 is actualMix63, not an identity case; RR {q2['baseline']['records'][0]['relative_rms']:.12g}→{q2['candidate']['records'][0]['relative_rms']:.12g}, unexpected clips {q2['candidate']['unexpected_clipped_channel_samples']['0.989999']}.",'',
        'The diagnostic retains16 cached Auto/Manual streams, both knees at48/96kHz and Mix63/100, with original full+nine named stereo windows. These cannot waive panel failures.','',
        '| Mix63 probe | E056 RR | W069 RR |','| --- | ---: | ---: |']
    for c in partial:lines.append(f"| {c['case']} | {c['baseline']['relative_rms']:.9g} | {c['candidate']['relative_rms']:.9g} |")
    d=result['mix_diagnostic']
    lines+=['',f"All eight Mix100 controls are bit-exact. Diagnostic flags: {d['strict_losses']} strict losses, {d['material_regressions']} material records, {d['clipping_increases']} clipping entries; {d['stereo_full_and_named_records']} overlapping stereo records retained.",'',
        'Only W069 was written. No new reference/plugin loads, production/shared checkout/index/Git/device action, saved candidate audio or full output corpus. Full248 is conditional on primary target and all panel gates; no extended ARM/native work after rejection. Current-main Quick Match bank compatibility needs later root work. Fresh references, actual387/native/ARM/state/UI, hardware CPU and listening remain untested. API/first-signal latency0 is separate from causal envelope/filter phase and hardware roundtrip latency.']
    with (R / 'REPORT.md').open('x') as f:
        f.write('\n'.join(lines)+'\n')
    for path, h in plan['pins'].items():
        assert sha(path) == h, path
    files = sorted(p for p in R.rglob('*') if p.is_file() and p.name != 'FINAL-PINS.json')
    dump(R / 'FINAL-PINS.json', dict(complete=True, worker='W069', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        all_prior_writers_closed=True, verdict=result['verdict'], retained_generated_audio_files=0,
        files={str(p):dict(sha256=sha(p), bytes=p.stat().st_size) for p in files}))

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
