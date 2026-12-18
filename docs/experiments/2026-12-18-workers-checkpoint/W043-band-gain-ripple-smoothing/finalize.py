from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime,hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def write(p,o):
    with Path(p).open('x') as f:f.write(json.dumps(o,indent=2,allow_nan=False)+'\n')

def main():
    plan=read(R/'PLAN-FREEZE.json');science=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    audit=read(R/'AUDIT.json');engineering=read(R/'MINIMAL-ENGINEERING.json')
    assert audit['all_pass'] and engineering['all_pass'] and science['complete']
    assert not science['development_eligible'] and not science['panel_regression_gates_pass']
    for p,h in plan['pins'].items():assert sha(p)==h,p
    for p,h in read(R/'AUDIT-FREEZE.json')['pins'].items():assert sha(p)==h,p
    fast=[]
    for name in plan['target_cases']:
        row=read(R/'science/cases'/(name+'.json'))
        fast.append(dict(case=name,baseline=row['baseline']['records'][0],candidate=row['candidate']['records'][0]))
    result=dict(complete=True,worker='W043',experiment_count=1,baseline_commit=plan['baseline_commit'],
        verdict='REJECT_PROSPECTIVE_TEST',outcome_type='COMPLETED_SCIENTIFIC_REJECTION',
        scientific_outcome='Fast3 target passes; material regression veto fails, so no model promotion.',
        setup_failure=False,partial_coverage=True,development_eligible=False,true_acceptance=False,
        primary_target_pass=True,panel_regression_gates_pass=False,
        coverage=audit['coverage'],strict_losses=0,material_records=43,clipping_count_increases=0,
        material_cases=audit['material_cases'],strict_record_counts=audit['strict_record_counts'],
        positive_delta_record_count=len(audit['positive_delta_records']),reference_zero_record_count=len(audit['reference_zero_records']),
        panel_means=panel['panel_means'],target_means=panel['target_means'],target_fractional_improvements=audit['target_fractional_improvements'],target_cases=fast,q2=audit['q2'],
        minimal_engineering=engineering,baseline_identity=dict(all_pass=True,cases=21,full_and_named_scalars_exact=True),
        scalar_gate_and_source_audit=dict(all_pass=True,scope=audit['scope'],independent_fsum_mean_max_delta=audit['independent_fsum_mean_max_delta']),
        model=plan['equations'],source_scope=audit['source_scope'],
        full248_evaluated=False,seen_W037_eight_spectrum_diagnostic_evaluated=False,
        conditional_block_sanitizer_CPU_evaluated=False,conditional_extensions_skipped_reason='Initial21 regression veto as predeclared; no retune or fallback.',
        unevaluated_groups=science['unevaluated_groups'],
        candidate_audio_arrays_saved=0,new_reference_calls=0,production_edits=0,Git_mutations=0,device_actions=0,
        latency=dict(API_reported=0,neutral_impulse_rates=[8000,44100,48000,88200,96000,192000],input_and_output_nonzero_frame=17,added_audio_FIFO=False,scope='Neutral unit/onset tests andAPI readbacks; causal attenuation response is separate. No active-signal delay fit or hardware/format latency test.'),
        limits=['Seen-development21/248 only, original raw128 controls and windows. No fresh reference acceptance.','No spectrum rerender: improvement does not establish reduced W037 modulation-bin error or vendor architecture.','No actual native387/ARM/state/UI/hardwareCPU/listening/ABX or audible-identity result.','Same-worker saved-scalar gate/source audit, not a second reviewer or independent waveform metric rerender.'],
        interruption_record=plan['communication_interruption'],
        pins=dict(plan_sha256=sha(R/'PLAN-FREEZE.json'),candidate_library_sha256=sha(R/'libcandidate.dylib'),candidate_dynamics_sha256=sha(R/'candidate/include/focus/dynamics.hpp'),patch_sha256=sha(R/'candidate.patch'),science_result_sha256=sha(R/'science/RESULT.json'),audit_sha256=sha(R/'AUDIT.json')))
    write(R/'RESULT.json',result)
    report='''# W043 — band-gain ripple smoothing

The single fixed candidate is **rejected**. Fast/deep Hard target means improve by 3.3115% in both absolute and relative RMS, with mean peak error 3.0252% lower. The unchanged regression gates still fail: 43 material records across six streams. No alternative frequency constant, model or fallback was tried.

After the original clamped float gain target, each band has a double gain state reset to 1. Its coefficient is `1-exp(-2*pi*f_b/sr)`, using that band's unchanged stored physical center frequency. Each sample updates `g += (double(target)-g)*c` before audio and casts to the original float band gain. When the float target equals 1, state and output are set to exactly 1 immediately. All analysis, detector/envelope, target law, curve, accepted E056 shelf, root/table, master gain and routing code remain unchanged. No W031 bank is included.

This is a hypothesis about active-attenuation gain ripple, distinct from the rejected attack/release-coefficient shaped-gain ballistics, 20 ms Speed-coefficient smoothing, amplitude/dB Priority/Tilt smoothing and double-gain/analytic-root precision models. Before freezing, 627 cached dynamics headers were checked; none matched this candidate exactly. W037's observed Hard/Speed1 modulation-bin concentration motivates the experiment, but neither that observation nor the present improvement identifies vendor architecture.

| Fast Hard target | Baseline absolute RMS | Candidate absolute RMS | Baseline relative RMS | Candidate relative RMS |
| --- | ---: | ---: | ---: | ---: |
| 44.1 kHz | .0215620637352 | .0208500292017 | .319725242459 | .309167096603 |
| 48 kHz | .0215645193950 | .0208514542237 | .319771748511 | .309197986471 |
| 96 kHz | .0215918645233 | .0208738137813 | .320158772639 | .309511695636 |

The fast3 mean ABS changes .0215728158845 to .0208584324023, RR .319885254536 to .309292259570, and peak .242096995314 to .234773044785. This passes the prospective at-least-1% ABS/RR improvement and nonincreasing peak requirement. Whole-panel means also improve: ABS .0335979108541 to .0322743490715, RR .131525213576 to .126555022721, peak .437621356254 to .435640052582. Means do not waive individual failures.

All 21 initial streams complete: the canonical default19 plus three W003 fast targets deduplicate to 21. There are 827 original named records and two supplemental prefix aliases, or 850 total records including primary full records. All 73 baseline strict records remain strict, with zero strict losses and no per-case unexpected-clipping count increases under either .989999 or legacy .99 convention. Sixteen zero-reference records retain their flags and denominator conventions. All 172 positive-delta records remain in the scalar audit.

The 43 material records comprise two in guard-auto-hard88.2, three cold480 records in case08 (two original aliases plus the explicit supplemental alias), four in fresh-knee09, one in guard-auto-soft192, 26 in Priority/Tilt automation and seven in Knee automation. These records include overlapping and projected windows and are not 43 independent failures. Case08 cold480 RR worsens .0368002000483 to .0404628274980. Hard88.2 first20ms stereo peak error worsens .332861959934 to .360399156809. Original full frames, window bounds/projections and clipping samples remain included; no gain/time/phase fit, alignment, resampling, extra reset/preroll or clipped omission is used.

The q2 full ABS changes .0121256149849 to .0118066604706 and RR .220600723414 to .214797999455, with unexpected clipping zero in both. The earlier large q2 fix belongs to accepted E056 and is not credited to W043. Full248/nested complete means and the seen W037 eight-stream spectrum extension are unevaluated because initial regression qualification failed. No spectrum result establishes that W037 modulation-bin error itself was reduced.

Before candidate science, minimal engineering passes: 96 coefficient checks against independent `-expm1` evaluation (maximum error 1.11023e-16), 393216 actual per-sample recurrence/float-cast checks (maximum error zero), 288 explicit unity/reset checks, 393312 finite/domain checks and six neutral impulse/API-zero cases at 8/44.1/48/88.2/96/192 kHz. Positive coefficients at these rates are at most 1, so the nonunity update is convex in the represented target/state domain. Unity snapping is tested after deliberately nonunity state. The current-main baseline reproduces all 21 cached arrays uint32-exact and every full/named scalar before candidate output.

API latency remains zero; the neutral impulse input/output first nonzero sample is 17 in all six rates. This separates unchanged audio onset/API behavior from the changed causal attenuation response. There is no added audio FIFO or staging. Active format/hardware latency was not measured. Costly block/reset/sanitizer/CPU work was prospectively conditional and was not run after scientific rejection.

The pre-output plan/source/library/data/panel/gate freeze SHA256 is `d5a216e4682fd602ee746e4783fc19a744c05e622c8d9d5659694a05fb3c0a28`. Only isolated dynamics.hpp changes; the other seven DSP headers and core transport are byte-identical to current E056. A separately frozen same-worker scalar audit independently reconstructs strict/material/clipping gates, original metadata and primary means with math.fsum (maximum mean difference below 1e-15), source scope and absence of saved media. It is not an independent waveform metric replay or a second reviewer.

Root reported a transport disconnect during initial read-only preparation. At continuation the W043 lane did not yet exist and no W043 executor had launched; that interruption is preserved in the freeze, with no repeated or erased scientific variant. All runs then completed without setup failures. Every candidate stream is processed casewise in memory and discarded after scalar scoring. No audio files or reference calls, Git/index changes, production/native-wrapper edits or device actions occurred. Actual387/ARM/state/UI, hardwareCPU, listening, fresh acceptance and audible identity remain untested. This is a completed development rejection, with partial coverage and no promotion eligibility.

`science/RESULT.json` retains all vetoes and case pins; `RESULT.json` is the consolidated scalar handoff; `candidate.patch` is the exact private research change. Final pins are sealed after all run/audit writers close.
'''
    with (R/'REPORT.md').open('x') as f:f.write(report)
    files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
    write(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker='W043',all_run_and_audit_writers_closed=True,files=files,source_and_input_pins_reverified=True,output_audio_files=0))

if __name__=='__main__':main()
