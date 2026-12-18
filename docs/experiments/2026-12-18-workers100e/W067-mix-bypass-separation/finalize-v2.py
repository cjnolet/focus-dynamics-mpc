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
    diagnostic = read(R / 'W060-DIAGNOSTIC.json')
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
    partial = [dict(case=c['case'], baseline=c['baseline']['records'][0], candidate=c['candidate']['records'][0])
        for c in diagnostic['cases'] if c['mix'] == 63]
    q2 = next(c for c in rows if c['case'] == 'speed-dev-soft-combined-r96000-q2p0')
    eligible = science['development_eligible']
    result = dict(complete=True, worker='W067', experiment_count=1, candidate_count=1, fitted_parameters=0,
        verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW' if eligible else 'REJECT_SEPARATE_MIX_BYPASS_AMPLITUDE_TOPOLOGY',
        scientific_failure=not eligible, setup_failure=False,
        setup_correction='Original independent Mix recurrence uint64-exact predicate failed796times at max5.55e-17; corrected bound8*epsilon*(n+1) is conservative for two bounded nonexpansive independently optimized binary64 recurrences. Original failed executable/logs retained; candidate and all science gates unchanged.', development_eligible=eligible, production_acceptance=False,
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
        W060_diagnostic=dict(diagnostic_only=True, streams=len(diagnostic['cases']),
            stereo_full_and_named_records=sum(len(c['candidate']['records']) for c in diagnostic['cases']),
            partial_mix63_full=partial, fullmix100_all4_bitexact=all(c['candidate_baseline_bitexact'] for c in diagnostic['cases'] if c['mix']==100),
            strict_losses=sum(len(c['changes']['strict_losses']) for c in diagnostic['cases']),
            material_regressions=sum(len(c['changes']['material_regressions']) for c in diagnostic['cases']),
            clipping_increases=sum(len(c['changes']['clipping_count_increases']) for c in diagnostic['cases']),
            cannot_waive_science_gates=True),
        new_reference_calls=0, candidate_audio_arrays_saved=0, no_audio_FIFO=True, no_fit_or_alignment=True,
        source_scope='One private E056 dynamics.hpp correction only; currentmainQuickMatchbank/native387 compatibility remains untested.',
        skipped=['freshreference', 'actual387native', 'ARM', 'state/UIintegration', 'hardwareCPU', 'listening/audibleidentity'] + ([] if science['full248_evaluated'] else ['conditionalfull248: target and/or regression gates failed']),
        limits=['Cached seen development references only; lower aggregate residuals do not override original per-record/clip failures.',
            'API0 and input-relative first-signal onset0 do not imply absence of causal filter/envelope phase or hardware latency.',
            'Defined amplitude routing implementation tests do not prove vendor internals or arbitrary LTV stability.'],
        plan_sha256=sha(R / 'PLAN-FREEZE.json'), science_result_sha256=sha(R / 'science/RESULT.json'),
        source_patch_sha256=sha(R / 'candidate.patch'), final_free_bytes=shutil.disk_usage(R).free)
    dump(R / 'RESULT.json', result)
    t, p = panel['target_means'], panel['panel_means']
    lines = ['# W067: separate internal Mix and outer Bypass', '',
        '**'+result['verdict']+'**. The single fixed candidate separates W064 amplitude-band Mix from the outer Bypass crossfade. All full-Mix Bypass identity checks pass; scientific panel gates determine the separate model verdict.', '',
        'Internal Mix `m` resets to 1 and tracks clamped Mix with the original event-sample 20 ms recurrence even during Bypass. Outer `q` resets to 1 (first requested Bypass sets it to 0), tracks Bypass?0:1 with 10 ms entering and 20 ms leaving. Original master gain is `g`; internal master is `(1-m)+m*g`, and each effective float band is `((1-m)+m*g*rawBand)/master`. The original float adjacent ratios, approximate sixth root and E056 shelves synthesize these bands. Output is `clip(input+q*(master*filteredWet-input))`. At exact `m==1`, raw float bands and the exact original `input+q*(g*originalWet-input)` arithmetic are preserved. No detector/curve/envelope law, fit, FIFO, staged delay or fallback changes.', '',
        'PLAN-FREEZE.json pinned the one source, equations, source/library/data hashes and engineering/science scripts before outputs. The exact W064 fixed default19+fast+34 partial-Mix/Auto target selection gives 51 streams. Target requires at least 1% lower primary ABS and RR means and nonincreasing peak. Original strict/material/clipping/panel/nested gates remain unchanged.', '',
        '| Whole-stream mean | E056 | W067 |', '| --- | ---: | ---: |']
    for label, m, key in [('Target ABS', t, 'absolute_rms'), ('Target RR', t, 'relative_rms'), ('Target peak', t, 'peak_error'),
        ('Panel ABS', p, 'absolute_rms'), ('Panel RR', p, 'relative_rms'), ('Panel peak', p, 'peak_error')]:
        lines.append(f"| {label} | {m['baseline'][key]:.12g} | {m['candidate'][key]:.12g} |")
    lines += ['', f"Primary target pass: {result['primary_target_pass']}. Panel regression gates pass: {result['panel_regression_gates_pass']}. Coverage: {result['coverage']['full']} full streams, {result['coverage']['original_named']} original named records, {result['coverage']['supplemental_prefix_aliases']} supplemental aliases; {records} overlapping records total. Of {strict_before} baseline strict records, {result['strict_loss_count']} are lost. Material regressions: {result['material_regression_count']}; unexpected clipping increases: {len(clips)} unique cases ({result['clipping_convention_entries']} convention entries). Invalid renders: {len(science['invalid_cases'])}. All {zero_references} zero-reference records and {len(positive)} positive-delta records remain. Exact failure lists are in science/RESULT.json and original per-case JSON; means do not waive failures.", '',
        f"Engineering passes {engineering['static_control_rows']} amplitude-control rows, {engineering['constant_frequency_checks']} independent complex constant-frequency checks, {engineering['independent_Mix_Bypass_samples']} paired sample updates proving internal Mix/raw detectors/bands/shelf coefficients and histories independent from Bypass, finite/domain/reset/block/zero-count/neutral-wire checks, and six input-relative onset/API0 cases. Actual cached full-Mix identity: {result['fullwet_identity']['cached_streams']} streams/{result['fullwet_identity']['cached_channel_samples']} channel samples, including {', '.join(result['fullwet_identity']['cached_bypass_streams'])}. Twelve procedural full-Mix automation streams (initial active and initial Bypass across six rates) add {result['fullwet_identity']['procedural_channel_samples']} bit-exact samples. Canonical q2 is actual Mix63 and is not an identity case; its RR is {q2['baseline']['records'][0]['relative_rms']:.12g}→{q2['candidate']['records'][0]['relative_rms']:.12g}, with {q2['candidate']['unexpected_clipped_channel_samples']['0.989999']} unexpected clips.", '',
        'The separately frozen W060 diagnostic uses four partial-Mix63 probes and four Mix100 identity controls, all original full/nine named stereo windows and the already-proven identical permanent paired input. It cannot waive broad panel failures.', '',
        '| W060 Mix63 | E056 RR | W067 RR |', '| --- | ---: | ---: |']
    for c in partial:
        lines.append(f"| {c['case']} | {c['baseline']['relative_rms']:.9g} | {c['candidate']['relative_rms']:.9g} |")
    d = result['W060_diagnostic']
    lines += ['', f"All four Mix100 controls are bit-exact. Diagnostic flags: {d['strict_losses']} strict losses, {d['material_regressions']} material records, {d['clipping_increases']} clipping entries; {d['stereo_full_and_named_records']} overlapping stereo records retained.", '',
        'The original engineering stopped before scientific scoring on796 exact independent Mix recurrence comparisons (maximum5.55e-17). Additive ENGINEERING-CORRECTION-FREEZE.json replaces only that inappropriate independent binary64 bit-equality predicate with8*epsilon*(sampleIndex+1), derived by bounding each independent bounded-state update and nonexpansive error propagation. Direct active-versus-Bypass Mix/raw detector/band/shelf/history identity and independent Bypass recurrence equality remain exact. The original failure is retained; candidate/source/equations and all scientific gates are unchanged.', '',
        'Only this assigned lane was written. No Waves load/new reference, source/index/Git/device action, candidate audio file or output corpus was created. No retune followed output inspection. Full248 runs only after target plus all fixed-panel gates qualify; skipped validations are enumerated in RESULT.json. Root owns any current-main Quick Match bank, native387/ARM/state/UI reconciliation and acceptance. There is no hardware CPU, listening, audible identity or vendor architecture claim.']
    with (R / 'REPORT.md').open('x') as f:
        f.write('\n'.join(lines)+'\n')
    for path, h in plan['pins'].items():
        assert sha(path) == h, path
    files = sorted(p for p in R.rglob('*') if p.is_file() and p.name != 'FINAL-PINS.json')
    dump(R / 'FINAL-PINS.json', dict(complete=True, worker='W067', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        all_prior_writers_closed=True, verdict=result['verdict'], retained_generated_audio_files=0,
        files={str(p):dict(sha256=sha(p), bytes=p.stat().st_size) for p in files}))

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
