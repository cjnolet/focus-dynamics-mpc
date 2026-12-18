from pathlib import Path
import sys
sys.dont_write_bytecode = True
import datetime, hashlib, json

R = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())

def write(path, value):
    with Path(path).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')

def main():
    plan = read(R / 'PLAN-FREEZE.json')
    science = read(R / 'science/RESULT.json')
    panel = read(R / 'science/PANEL.json')
    audit = read(R / 'AUDIT.json')
    engineering = read(R / 'MINIMAL-ENGINEERING.json')
    identity = read(R / 'BASELINE-IDENTITY.json')
    assert audit['all_pass'] and engineering['all_pass'] and identity['all_pass'] and science['complete']
    assert not science['development_eligible'] and not science['panel_regression_gates_pass']
    for frozen in [plan, read(R / 'AUDIT-FREEZE.json')]:
        for path, digest in frozen['pins'].items():
            assert sha(path) == digest, path
    targets = []
    for name in plan['target_cases']:
        row = read(R / 'science/cases' / (name + '.json'))
        targets.append(dict(case=name, baseline=row['baseline']['records'][0], candidate=row['candidate']['records'][0]))
    result = dict(complete=True, worker='W045', experiment_count=1, baseline_commit=plan['baseline_commit'],
          verdict='REJECT_PROSPECTIVE_TEST', outcome_type='COMPLETED_SCIENTIFIC_REJECTION',
          scientific_outcome='Fast3 target passes; seven material records veto the fixed envelope-before-gain pole.',
          setup_failure=False, partial_coverage=True, development_eligible=False, true_acceptance=False,
          primary_target_pass=science['primary_target_pass'], panel_regression_gates_pass=False,
          coverage=audit['coverage'], strict_losses=audit['strict_losses'], material_records=audit['material_records'],
          material_case_counts=audit['material_case_counts'], clipping_count_increases=audit['clipping_count_increases'],
          strict_record_counts=audit['strict_record_counts'],
          positive_delta_record_count=len(audit['positive_delta_records']), reference_zero_record_count=len(audit['reference_zero_records']),
          panel_means=panel['panel_means'], target_means=panel['target_means'],
          target_fractional_improvements=audit['target_fractional_improvements'], target_cases=targets, q2=audit['q2'],
          minimal_engineering=engineering,
          baseline_identity=dict(all_pass=True, cases=len(identity['cases']), arrays_uint32_exact=True, full_and_named_scalars_exact=True),
          scalar_gate_and_source_audit=dict(all_pass=True, scope=audit['scope'], independent_fsum_mean_max_delta=audit['independent_fsum_mean_max_delta']),
          model=plan['equations'], source_scope=audit['source_scope'],
          full248_evaluated=False, seen_W037_eight_spectrum_diagnostic_evaluated=False,
          conditional_block_sanitizer_CPU_evaluated=False,
          conditional_extensions_skipped_reason='Initial21 material regression veto as predeclared. No retune or fallback.',
          unevaluated_groups=science['unevaluated_groups'], candidate_audio_arrays_saved=0,
          new_reference_calls=0, production_edits=0, Git_mutations=0, device_actions=0,
          latency=dict(API_reported=0, neutral_and_active_impulse_rates=[8000,44100,48000,88200,96000,192000],
                       input_and_output_first_nonzero_frame=17, added_audio_FIFO=False, added_control_staging=False,
                       scope='Minimal unit/onset tests plus raw128 API readbacks. Added causal envelope state changes attenuation response; it is separate from API/audio onset. No hardware or active-format latency test.'),
          limits=['Seen-development21/248 only; no fresh reference acceptance.',
                  'No W037 spectrum extension after veto; error improvement does not demonstrate reduced modulation-bin error or vendor architecture.',
                  'No actual native387/ARM/state/UI/hardwareCPU/listening/ABX/audible-identity validation.',
                  'Same-worker scalar/source audit, not a second reviewer or independent waveform metric rerender.'],
          pins=dict(plan_sha256=sha(R / 'PLAN-FREEZE.json'), candidate_library_sha256=sha(R / 'libcandidate.dylib'),
                    candidate_dynamics_sha256=sha(R / 'candidate/include/focus/dynamics.hpp'),
                    patch_sha256=sha(R / 'candidate.patch'), science_result_sha256=sha(R / 'science/RESULT.json'), audit_sha256=sha(R / 'AUDIT.json')))
    write(R / 'RESULT.json', result)
    table = '\n'.join('| ' + row['case'].rsplit('-r', 1)[1] + ' | ' +
            ' | '.join(f"{row[label][key]:.12g}" for key in ['absolute_rms', 'relative_rms'] for label in ['baseline', 'candidate']) + ' |'
            for row in targets)
    tm, pm = panel['target_means'], panel['panel_means']
    improvement = audit['target_fractional_improvements']
    report = f'''# W045 — detector-envelope ripple filter

The one fixed candidate is **rejected**. Fast/deep Hard target means improve by {100 * improvement['absolute_rms']:.6f}% in absolute RMS and {100 * improvement['relative_rms']:.6f}% in relative RMS, with mean peak error {100 * improvement['peak_error']:.6f}% lower. Seven material records across four streams still fail the unchanged gates. No frequency constant, model, initialization or fallback was tried after this outcome.

The existing asymmetric absolute-amplitude envelope `energy` is unchanged. Immediately after that update, each band updates a new double state `filteredEnergy += (energy-filteredEnergy)*c`, where `c=1-exp(-2*pi*f_b/sr)` uses the unchanged stored physical band center. The state resets to zero and is used in all hard, soft and reciprocal gain-law energy terms. The original threshold floor, gain law, float cast, roots, shelves, master processing, tables and curves are unchanged. The public `detectorEnvelopes()` getter still returns the raw first-stage `energy`.

This location is before the parameter-controlled gain law. It adds no post-gain smoother, unity snap or control staging. Threshold, Priority and Knee retain their original paths into the gain law, including their existing smoothing. Unlike the prior two-half-tau experiment, it does not change either represented asymmetric coefficient. Unlike RMS, quadrature and FOH hypotheses, it changes neither rectification nor raw detector forcing/integration. W043 instead filtered the gain after the law. The exact candidate matched none of 628 cached dynamics headers; prior model reports and equations were reviewed. Exact header identity alone is not a proof about every possible semantically equivalent prior program.

| Fast Hard rate | Baseline absolute RMS | Candidate absolute RMS | Baseline relative RMS | Candidate relative RMS |
| --- | ---: | ---: | ---: | ---: |
{table}

The three-target mean ABS changes {tm['baseline']['absolute_rms']:.12g} to {tm['candidate']['absolute_rms']:.12g}, RR {tm['baseline']['relative_rms']:.12g} to {tm['candidate']['relative_rms']:.12g}, and peak {tm['baseline']['peak_error']:.12g} to {tm['candidate']['peak_error']:.12g}. The prospective at-least-1% ABS/RR reduction and nonincreasing peak target passes. Panel means also improve: ABS {pm['baseline']['absolute_rms']:.12g} to {pm['candidate']['absolute_rms']:.12g}, RR {pm['baseline']['relative_rms']:.12g} to {pm['candidate']['relative_rms']:.12g}, peak {pm['baseline']['peak_error']:.12g} to {pm['candidate']['peak_error']:.12g}. These means do not waive individual vetoes.

All 21 initial streams complete: canonical default19 plus the three fast targets deduplicate to21. The scalar record retains827 original named windows, two supplemental aliases and21 primary full records, totaling850 records. All73 baseline strict records stay strict. There are zero strict losses and zero increased unexpected-clipping counts under both .989999 and legacy .99 conventions. All {len(audit['reference_zero_records'])} zero-reference records retain their flags and denominator convention; all175 positive-delta records remain in the audit.

The seven material records are two Hard88.2 onset projections, three aliases of case08 cold `[0,480)` stereo, one Soft192 onset MID projection and one Priority/Tilt late stereo window. These are four streams, not seven independent failures. Case08 cold480 RR worsens .0368002000483 to .0406857176293. Hard88.2 first20ms stereo peak worsens .332861959934 to .351970613003. Soft192 first20ms MID RR worsens .200606244469 to .215399962942 and peak .946576282382 to1.03457284073. Priority/Tilt `late15` `[686400,691200)` stereo RR worsens .0138592230600 to .0152854205124. All original frames, projections and clipped samples remain included.

The q2 full ABS changes .0121256149849 to .0118301180740, RR .220600723414 to .215224762492 and peak .128186777234 to .125694721937; unexpected clipping remains zero under both conventions. The earlier large burst/clipping correction belongs to accepted E056 and receives no W045 credit. Full248/nested complete means and the seen W037 eight-stream spectrum extension remain unevaluated because the initial panel fails. W037 motivated the location, but this run does not establish reduced modulation-bin error or vendor architecture.

Before candidate science, minimal engineering passes at8/44.1/48/88.2/96/192kHz:96 coefficients against independent `-expm1` (maximum error1.11023e-16);393216 actual-process one-pole updates against independent affine scalar evaluation (maximum error1.38778e-17);393216 direct gain-law/float-cast checks through Threshold/Priority/Knee/Speed changes;192 zero-reset checks;393312 finite/nonnegative convex-domain checks; and417792 raw-energy getter checks. Filtered state differs from raw on376740 tested band-samples, so the new state is exercised. Six neutral and six active impulse/API checks pass with input and output first nonzero sample17, and API latency0. All21 baseline arrays reproduce uint32-exact, with every full/named scalar and metadata exact, before candidate waveform rendering.

The causal envelope pole can change attenuation timing without adding an audio FIFO or control staging. Audio onset/API checks do not establish unchanged active frequency-dependent phase, native-format or hardware latency. Full block/reset engineering, sanitizers and CPU testing were prospectively conditional on scientific qualification and were not run after the veto.

The pre-output plan/source/library/data/panel/gate freeze SHA256 is `{sha(R / 'PLAN-FREEZE.json')}`. Only isolated `dynamics.hpp` differs; the other seven headers and core transport are byte-identical to current E056. The separate same-worker scalar/source audit reconstructs all strict/material/clipping decisions and primary means with `math.fsum` (maximum mean difference {audit['independent_fsum_mean_max_delta']:.6g}), and reverses the seven exact source edits back to baseline byte-for-byte. It is not a second reviewer or an independent waveform metric replay.

All setup/compilation/execution checks completed without failure. Candidate audio is processed one case at a time in memory and discarded after scalar scoring; no audio files, dense arrays, reference calls, Git/index edits, production/UI/native-wrapper changes or device actions occurred. Actual387/ARM/state/UI, hardwareCPU, listening, fresh acceptance and audible identity remain untested. This is a completed development rejection with partial coverage and no promotion eligibility.

`science/RESULT.json` retains every veto; `RESULT.json` is the consolidated scalar handoff, and `candidate.patch` is the exact private research change. Final pins are sealed after all run/audit writers close.
'''
    with (R / 'REPORT.md').open('x') as f:
        f.write(report)
    files = {str(p.relative_to(R)): sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name != 'FINAL-PINS.json'}
    write(R / 'FINAL-PINS.json', dict(complete=True, created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
          worker='W045', all_run_and_audit_writers_closed=True, files=files,
          source_and_input_pins_reverified=True, output_audio_files=0))

if __name__ == '__main__':
    main()
