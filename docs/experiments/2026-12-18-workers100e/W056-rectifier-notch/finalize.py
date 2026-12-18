from pathlib import Path
import sys
sys.dont_write_bytecode = True
import collections, datetime, hashlib, json

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def dump(p, value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

plan = read(R / 'PLAN-FREEZE.json')
science = read(R / 'science/RESULT.json')
panel = read(R / 'science/PANEL.json')
engineering = read(R / 'MINIMAL-ENGINEERING.json')
for p, h in plan['pins'].items():
    assert sha(p) == h, p
rows = [read(v['path']) for v in science['cases'].values()]
strict = sum(q['strict'] for row in rows for q in row['baseline']['records'])
zero = sum(q['reference_zero_energy'] for row in rows for q in row['baseline']['records'])
positive = sum(any(b[k] > a[k] for k in ['absolute_rms', 'relative_rms', 'peak_error'])
    for row in rows for a, b in zip(row['baseline']['records'], row['candidate']['records']))
material = dict(collections.Counter(q['case'] for q in science['material_regressions']))
clips = [q for q in science['clipping_count_increases'] if q['convention'] == '0.989999']
gains = {k: 1. - panel['target_means']['candidate'][k] / panel['target_means']['baseline'][k]
    for k in ['absolute_rms', 'relative_rms', 'peak_error']}
source = Path('PRIVATE-WORKTREES/idx-workers100e/focus-dynamics-mpc')
unchanged = [p for p in sorted((R / 'candidate/include/focus').glob('*.hpp')) if p.name != 'dynamics.hpp']
unchanged += [R / 'candidate/tools/core_stream.cpp']
for p in unchanged:
    assert sha(p) == sha(source / p.relative_to(R / 'candidate')), p
assert engineering['all_pass'] and len(rows) == 21 and not science['development_eligible']
assert not list(R.rglob('*.npy')) and not list(R.rglob('*.f64')) and not list(R.rglob('*.wav'))
result = dict(complete=True, worker='W056-rectifier-notch', experiment_count=1,
    classification='SCOPED_SCIENTIFIC_REJECTION_WITH_PASSING_MINIMAL_ENGINEERING',
    verdict=science['verdict'], development_eligible=False, true_acceptance=False,
    candidate_count=1, fitted_parameters=0, fallback_or_retune_count=0, setup_failures=0,
    baseline_commit=plan['baseline_commit'], plan_sha256=sha(R / 'PLAN-FREEZE.json'),
    source_patch_sha256=sha(R / 'candidate.patch'), candidate_library_sha256=sha(R / 'libcandidate.dylib'),
    scope='One unit-DC second-order detector rectifier notch before unchanged asymmetric EMA; original safe analysis bandwidth, alias of2physicalcenter, nonnegative forcing clamp. No audio FIFO.',
    primary_target_pass=panel['primary_target_pass'], primary_target_fractional_improvements=gains,
    target_means=panel['target_means'], panel_means=panel['panel_means'],
    panel_regression_gates_pass=panel['regression_gates_pass'], coverage=science['coverage'],
    total_metric_records=sum(len(row['candidate']['records']) for row in rows),
    baseline_strict_records=strict, strict_losses=len(science['strict_losses']),
    material_regression_records=len(science['material_regressions']), material_records_by_case=material,
    clipping_count_increase_cases=clips, clipping_convention_records=len(science['clipping_count_increases']),
    zero_reference_records_preserved=zero, positive_delta_records_retained=positive,
    invalid_cases=science['invalid_cases'], minimal_engineering=engineering,
    baseline_identity=dict(cases=len(read(R / 'BASELINE-IDENTITY.json')['cases']), bitexact=True, full_named_scalars_exact=True),
    source_scope=dict(changed=['include/focus/dynamics.hpp'], unchanged_other_headers=len(unchanged)-1, core_transport_unchanged=True),
    full248_evaluated=False, skipped='Full248, extended engineering, fresh, actual387/native/ARM/state/UI/CPU/listening after failed initial panel.',
    no_new_audio_FIFO=True, API_latency=0, neutral_and_active_first_nonzero_sample=17,
    latency_limit='Causal detector filter/envelope phase is distinct from API/first-signal latency; no native or hardware roundtrip claim.',
    candidate_audio_arrays_saved=0, new_reference_calls=0, production_edits=0, Git_mutations=0, device_actions=0,
    limits='Seen development21 only; no W037 spectrum extension, causal identification, fresh reference, audible identity or vendor architecture claim.',
    authoritative_science_result=dict(path=str(R / 'science/RESULT.json'), sha256=sha(R / 'science/RESULT.json')))
dump(R / 'RESULT.json', result)
report = f'''# W056 — rectifier ripple notch

The single frozen candidate is **rejected**. Fast3 full ABS improves {100*gains['absolute_rms']:.6f}% and RR {100*gains['relative_rms']:.6f}%, meeting the 1% target; mean peak improves {100*gains['peak_error']:.6f}%. The unchanged regression gates fail with {len(science['material_regressions'])} material records across {len(material)} cases and increased unexpected clipping in {len(clips)} cases. There are no strict losses or nonfinite cases. No retuning or fallback followed results.

Each original analysis magnitude is rectified/scaled as before, then passed through a causal unit-DC biquad notch before the unchanged asymmetric EMA. The notch frequency is the folded digital alias of twice the unchanged stored physical band center. Pole radius is `exp(-pi*B/sr)`, where B is the original analysis bandwidth clipped at its existing .499sr safe edge. Zeros lie on the unit circle; poles share their angle; a DC normalization scalar preserves the unclamped linear filter's constant response. The exact equations and DC/disabled-band edge handling are in `PLAN-FREEZE.json`. The result is clamped nonnegative before EMA, while filter history uses the unclamped output. States reset to zero. The original gain law, seven other headers and core transport remain byte-identical. There is no audio FIFO or control staging.

This differs from W045/W047's post-envelope pole, W043's amplitude-gain EMA, W048's log-gain EMA, and the prior RMS/quadrature/integration models. A bounded 636-file report/script/patch scan excluding nested source archives found no notch model; relevant detector reports were read. W037/W044 motivate a spectrally selective test but did not establish uniformly excessive model modulation. No vendor architecture is inferred.

| Mean metric | Baseline fast3 | Candidate fast3 |
| --- | ---: | ---: |
| Absolute RMS | {panel['target_means']['baseline']['absolute_rms']:.12g} | {panel['target_means']['candidate']['absolute_rms']:.12g} |
| Relative RMS | {panel['target_means']['baseline']['relative_rms']:.12g} | {panel['target_means']['candidate']['relative_rms']:.12g} |
| Peak error | {panel['target_means']['baseline']['peak_error']:.12g} | {panel['target_means']['candidate']['peak_error']:.12g} |

All21 default-plus-fast streams complete, retaining827 original named windows, two supplemental aliases and21 primary full records (850 total). All{strict} baseline strict records remain strict; {zero} zero-reference flags and {positive} positive-delta records remain. Panel ABS/RR/peak means improve but do not waive individual failures. Material records occur in case08 (5), fresh-knee09 (8), Soft192 (11), Priority/Tilt automation (12), Speed automation (9), Knee automation (16), and near-unity fractional Priority (2). Aliases/projections overlap and are not independent failures. Case08 cold480 RR worsens .0368002000483 to .0431873270966. Unexpected clipped channel-sample counts rise Hard88.2 3622→3739, case08 1273→1315, fresh-knee09 4292→5507 and Soft192 2978→4456 under both .989999 and legacy .99 conventions. Eight convention records represent four cases.

Minimal engineering passes at8/44.1/48/88.2/96/192kHz:92 enabled and four disabled rate-band instances;184 DC/notch response checks (maximum DC error {engineering['max_DC_error']:.6g}, notch response {engineering['max_notch_response']:.6g});23,644 independent direct-form-I vs actual transposed-form-II forcing checks (max error {engineering['max_recurrence_error']:.6g});613 negative internal values exercise the output clamp; stable finite coefficients, nonnegative detector/core domain, exact reset,18 block comparisons, six reset replays and12 edge passthrough checks. Six neutral and six active impulse cases preserve first nonzero sample17 and API latency0. These are audio-onset/API checks, distinct from causal detector phase; native/hardware roundtrip is untested. All21 immutable baseline arrays and full/named scalar metadata reproduce exactly before candidate reference outputs.

Full248, the W037 spectrum extension and costly engineering/ARM/native/UI/state/CPU tests are skipped after panel rejection. Coverage is seen development, with no fresh/audible/production acceptance. Candidate audio was held casewise in memory and discarded; no media/dense arrays were saved, no reference or vendor plugin was loaded, and no source outside this lane, Git/index, production wrapper, device or installed plugin changed. Preparation, compilation and execution had no setup failures. Root owns review and any merge.

Freeze SHA256 `{sha(R / 'PLAN-FREEZE.json')}`. `science/RESULT.json` retains every failed record; `RESULT.json` is the compact handoff. `candidate.patch` is the exact rejected research change. Final pins are sealed after all writers close.
'''
with (R / 'REPORT.md').open('x') as f:
    f.write(report)
pins = {str(p): sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name != 'FINAL-PINS.json'}
dump(R / 'FINAL-PINS.json', dict(complete=True, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    all_plan_pins_reverified=True, all_scientific_writers_closed=True,
    external_plan_pins=plan['pins'], files=pins, final_pin_file_excluded_from_self_hash=True))
