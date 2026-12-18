from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime, hashlib, json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())

def write(p,value):
    with Path(p).open('x') as stream:
        stream.write(json.dumps(value,indent=2,allow_nan=False)+'\n')

def main():
    plan=read(R/'PLAN-FREEZE.json')
    science=read(R/'science/RESULT.json')
    panel=read(R/'science/PANEL.json')
    audit=read(R/'AUDIT.json')
    engineering=read(R/'MINIMAL-ENGINEERING.json')
    identity=read(R/'BASELINE-IDENTITY.json')
    novelty=read(R/'NOVELTY.json')
    assert audit['all_pass'] and engineering['all_pass'] and identity['all_pass'] and science['complete']
    assert not science['development_eligible'] and not science['panel_regression_gates_pass']
    for pinset in [plan['pins'],read(R/'AUDIT-FREEZE.json')['pins']]:
        for p,h in pinset.items():
            assert sha(p)==h,p
    fast=[]
    for name in plan['target_cases']:
        row=read(R/'science/cases'/(name+'.json'))
        fast.append(dict(case=name,baseline=row['baseline']['records'][0],candidate=row['candidate']['records'][0]))
    pm,tm=panel['panel_means'],panel['target_means']
    improvements=audit['target_fractional_improvements']
    result=dict(complete=True,worker='W048',experiment_count=1,baseline_commit=plan['baseline_commit'],
        verdict='REJECT_PROSPECTIVE_TEST',outcome_type='COMPLETED_SCIENTIFIC_REJECTION',
        scientific_outcome='Fast3 target and panel means pass; material regressions and one per-case unexpected clipped-sample count increase veto promotion.',
        setup_failure=False,partial_coverage=True,development_eligible=False,true_acceptance=False,
        primary_target_pass=science['primary_target_pass'],panel_regression_gates_pass=False,
        coverage=audit['coverage'],strict_losses=audit['strict_losses'],material_records=audit['material_records'],material_cases=audit['material_cases'],
        clipping_count_increase_records=audit['clipping_count_increases'],clipping_count_increase_case_count=len(audit['clipping_count_increase_cases']),
        clipping_count_increases=science['clipping_count_increases'],strict_record_counts=audit['strict_record_counts'],
        positive_delta_record_count=len(audit['positive_delta_records']),reference_zero_record_count=len(audit['reference_zero_records']),
        panel_means=pm,target_means=tm,target_fractional_improvements=improvements,target_cases=fast,q2=audit['q2'],
        minimal_engineering=engineering,baseline_identity=dict(all_pass=True,cases=len(identity['cases']),full_and_named_scalars_exact=True),
        scalar_gate_and_source_audit=dict(all_pass=True,scope=audit['scope'],independent_fsum_mean_max_delta=audit['independent_fsum_mean_max_delta']),
        model=plan['equations'],source_scope=audit['source_scope'],
        novelty=dict(cached_dynamics_headers_checked=novelty['cached_dynamics_headers_checked'],exact_duplicates=novelty['exact_duplicates'],log_gain_search_hits=novelty['log_gain_identifier_or_exact_log_target_prior_hits'],distinction=novelty['distinction']),
        full248_evaluated=False,conditional_block_sanitizer_CPU_evaluated=False,
        conditional_extensions_skipped_reason='Initial21 material and clip vetoes as prospectively declared; no retune, new constant, approximation or fallback.',
        unevaluated_groups=science['unevaluated_groups'],candidate_audio_arrays_saved=0,new_reference_calls=0,production_edits=0,Git_mutations=0,device_actions=0,
        latency=dict(API_reported=0,neutral_impulse_rates=[8000,44100,48000,88200,96000,192000],neutral_and_active_input_and_output_nonzero_frame=17,added_audio_FIFO=False,added_control_staging=False,
            causal_response='MINIMAL-ENGINEERING.json separately records 96 physical-band constant-target log-reduction first-sample and63.2percent crossings; attenuation timing is not audio/API latency.',
            scope='Unit impulse andAPI tests; no hardware/format roundtrip or active-frequency phase equivalence claim.'),
        limits=['Seen-development21/248 only, original raw128 controls/windows. No fresh acceptance.',
            'Exact std::log/std::exp per nonunity band per sample has no measured real-timeCPU result: conditional cost study was skipped after scientific rejection.',
            'No W037 spectrum replay: target improvement alone does not establish reduced modulation-bin error or vendor architecture.',
            'No actual native387/ARM/state/UI/hardwareCPU/listening/ABX or audible identity result.',
            'Audit independently reconstructs saved scalar decisions/source, not waveform metrics or a second reviewer.'],
        pins=dict(plan_sha256=sha(R/'PLAN-FREEZE.json'),candidate_library_sha256=sha(R/'libcandidate.dylib'),candidate_dynamics_sha256=sha(R/'candidate/include/focus/dynamics.hpp'),patch_sha256=sha(R/'candidate.patch'),science_result_sha256=sha(R/'science/RESULT.json'),audit_sha256=sha(R/'AUDIT.json')))
    write(R/'RESULT.json',result)
    table='\n'.join('| '+str(row['case'].split('-r')[-1])+' | '+format(row['baseline']['absolute_rms'],'.12g')+' | '+format(row['candidate']['absolute_rms'],'.12g')+' | '+format(row['baseline']['relative_rms'],'.12g')+' | '+format(row['candidate']['relative_rms'],'.12g')+' |' for row in fast)
    report=f'''# W048 — log-gain ripple smoothing

The single fixed candidate is **rejected**. Fast/deep Hard target means improve by {100*improvements['absolute_rms']:.6f}% absolute RMS and {100*improvements['relative_rms']:.6f}% relative RMS; mean peak error falls {100*improvements['peak_error']:.6f}%. The unchanged gates still fail: {audit['material_records']} material records across six streams and one additional unexpected clipped channel sample in case08. No alternative, new constant, approximation or fallback was tried.

The original clamped float target is unchanged. Each band now has double natural-log gain state `ell`, reset to zero. Its coefficient is `c=1-exp(-2*pi*f_b/sr)`, using the unchanged stored physical band center and exactly W043's cutoff. Before audio, nonunity targets update `ell += (std::log(double(target))-ell)*c`, then `bandGain=float(std::exp(ell))`. When the float target equals1, state snaps to0 and gain to exactly1. All seven other DSP headers and core transport remain byte-identical to accepted E056; the four source replacements reverse to baseline byte-for-byte. Analysis, raw envelope, target law, curve, master processing, shelves, tables and roots are unchanged.

W048 tests a geometric gain EMA, whereas W043 used an arithmetic gain EMA at the same cutoff. The domain changes its Jensen mean and transient strength. W045 filtered detector energy before the gain law; prior shaped-gain ballistics used separate existing attack/release coefficients. Prior curve/Speed smoothing and gain/root precision also differ. Before outputs, {novelty['cached_dynamics_headers_checked']} cached dynamics headers yielded no exact candidate duplicate and no `logGainState` or exact-log-target hit. Relevant reports were reviewed; hashes and identifier searches alone do not prove absence of every semantically equivalent prior program. No W045 energy filter or W031 bank is included.

| Fast Hard rate | Baseline ABS | Candidate ABS | Baseline RR | Candidate RR |
| --- | ---: | ---: | ---: | ---: |
{table}

Fast3 mean ABS changes {tm['baseline']['absolute_rms']:.12g} to {tm['candidate']['absolute_rms']:.12g}, RR {tm['baseline']['relative_rms']:.12g} to {tm['candidate']['relative_rms']:.12g}, and peak {tm['baseline']['peak_error']:.12g} to {tm['candidate']['peak_error']:.12g}. This passes the prospective at-least1% ABS/RR reduction and nonincreasing peak target. Panel means also improve: ABS {pm['baseline']['absolute_rms']:.12g} to {pm['candidate']['absolute_rms']:.12g}, RR {pm['baseline']['relative_rms']:.12g} to {pm['candidate']['relative_rms']:.12g}, peak {pm['baseline']['peak_error']:.12g} to {pm['candidate']['peak_error']:.12g}. Means do not waive individual vetoes.

All21 initial streams complete: default19 plus three fixed fast targets deduplicate to21. The scalar record retains827 original named windows, two supplemental prefix aliases and21 primary full records, totaling850. All73 baseline strict records stay strict, with zero strict losses. All16 zero-reference records retain their flags and denominator conventions. All169 positive-delta records remain in the audit.

Material records comprise34 Priority/Tilt automation, six Knee automation, four fresh-knee09, two Hard88.2 onset projections, three case08 cold480 aliases and one Soft192 onset MID projection. Overlapping windows/projections/aliases are retained and are not50 independent failures. Case08 cold480 RR worsens .0368002000483 to .0404849220884; Hard88.2 first20ms stereo peak worsens .332861959934 to .358577489853; Soft192 onset MID RR worsens .200606244469 to .210833130063. Case08 unexpected-clipping count increases1273 to1274 under both .989999 and legacy.99 conventions: two convention records describe one per-case increase, not two added samples. Original full frames and clipped samples remain included.

The q2 full ABS changes {audit['q2']['baseline']['absolute_rms']:.12g} to {audit['q2']['candidate']['absolute_rms']:.12g}, RR {audit['q2']['baseline']['relative_rms']:.12g} to {audit['q2']['candidate']['relative_rms']:.12g}, and peak {audit['q2']['baseline']['peak_error']:.12g} to {audit['q2']['candidate']['peak_error']:.12g}; unexpected clipping remains zero under both conventions. E056's prior large burst/clipping correction receives no W048 credit. Full248 and complete nested means remain unevaluated because initial qualification failed. No new spectrum measurement establishes reduced W037 modulation-bin error.

Minimal engineering passed before scientific output at8/44.1/48/88.2/96/192kHz:96 coefficients against independent `-expm1` (max error {engineering['coefficient_max_error']:.6g});393216 actual-process log-state checks using independent affine rather than production delta-update form (max error {engineering['recurrence_max_error']:.6g});393216 geometric closed-form gain checks using `pow` (max error {engineering['closed_form_max_error']:.6g});288 unity-target/reset checks;393312 finite/log-domain checks. There are374180 nonunity targets, so the new path is exercised. The gain comparison uses a prospective float-rounding bound. All21 baseline arrays reproduce uint32-exact, and every original full/named scalar/metadata matches before candidate waveform rendering.

Six neutral and six active impulse/onset/API cases pass: first input and output nonzero sample17, API latency0. Separately,96 scalar band step-response summaries retain immediate causal gain movement at sample0 and the measured63.2% log-reduction crossing. Those describe attenuation response, not an audio delay. There is no added FIFO or control staging. No active-frequency phase equivalence, native-format or hardware roundtrip is established. Full block/reset/sanitizer andCPU work was prospectively conditional and skipped after rejection. Exact `std::log` and `std::exp` per nonunity band per sample therefore have no measured real-time cost claim.

The pre-output equations/source/library/data/order/panel/gate freeze SHA256 is `{sha(R/'PLAN-FREEZE.json')}`. A separately frozen same-worker audit reconstructs saved strict/material/clipping decisions, reference/metadata flags and primary means with `math.fsum` (maximum mean discrepancy {audit['independent_fsum_mean_max_delta']:.6g}), checks exact source reversal and absence of saved audio. It is not a second reviewer or independent waveform-metric replay. Plan and audit pins reverify unchanged.

Setup, compilation and execution completed without failures. Candidate audio was held one case at a time in memory and discarded after scalar scoring. No media/dense sample vectors, reference calls, production/native-wrapper/UI changes, Git/index mutations or device actions occurred. Actual387/ARM/state/UI, hardwareCPU, listening/ABX, fresh acceptance and audible identity remain untested. This is a completed scientific development rejection with partial coverage and no promotion eligibility.

`science/RESULT.json` retains every veto and per-case pin; `RESULT.json` is the consolidated scalar handoff; `candidate.patch` is the private research source change. Final pins are sealed after all run/audit writers close.
'''
    with (R/'REPORT.md').open('x') as stream:
        stream.write(report)
    files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
    write(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker='W048',all_run_and_audit_writers_closed=True,files=files,source_and_input_pins_reverified=True,output_audio_files=0))

if __name__=='__main__':
    main()
