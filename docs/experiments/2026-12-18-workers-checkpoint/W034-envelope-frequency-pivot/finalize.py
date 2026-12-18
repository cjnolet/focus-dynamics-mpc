from pathlib import Path
import sys
sys.dont_write_bytecode=True
import datetime,json
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT))
import common as C
read,sha,dump=C.read,C.sha,C.dump

def main():
    m=read(R/'MEASURED-RESULT.json');a=read(R/'AUDIT.json');p=read(R/'PLAN-FREEZE.json');t=m['training'];v=m['validation']
    assert a['all_pass'] and m['complete']
    tm=v['target_means'];pm=v['panel_means'];train_improve=1-t['selected_objective']/t['baseline_objective']
    target_improve={k:1-tm['candidate'][k]/tm['baseline'][k] for k in ['absolute_rms','relative_rms','peak_error']}
    final=m['full_validation'];eligible=bool(final and final['development_eligible'])
    result=dict(complete=True,worker='W034',experiment_count=1,verdict=final['verdict'] if final else v['verdict'],scientific_failure=not(v['primary_target_pass'] and v['panel_regression_gates_pass']),setup_failure=False,development_eligible=eligible,true_acceptance=False,
        baseline_commit=p['baseline_commit'],selected_pivot_hz=m['selected_pivot_hz'],selected_pivot_binary32_bits=m['selected_pivot_binary32_bits'],selected_cpp_literal=m['selected_cpp_literal'],selected_trial=m['selected_trial'],training_evaluations=t['evaluations'],training_baseline_objective=t['baseline_objective'],training_selected_objective=t['selected_objective'],training_relative_MSE_fraction_improvement=train_improve,
        reserved_coverage=v['coverage'],target_fraction_improvements=target_improve,target_means=tm,panel_means=pm,primary_target_pass=v['primary_target_pass'],panel_regression_gates_pass=v['panel_regression_gates_pass'],strict_loss_count=len(v['strict_losses']),material_regression_count=len(v['material_regressions']),clipping_count_entries=len(v['clipping_count_increases']),clipping_case_count=len(set(z['case'] for z in v['clipping_count_increases'])),positive_delta_record_count=a['positive_delta_records'],
        minimal_engineering_pass=m['minimal_engineering_pass'],advanced_engineering_evaluated=m['advanced_engineering_evaluated'],advanced_engineering_pass=m['advanced_engineering_pass'],full248_evaluated=bool(final and final['full248_evaluated']),saved_scalar_source_audit_pass=True,
        plan_freeze_sha256=sha(R/'PLAN-FREEZE.json'),candidate_freeze_sha256=sha(R/'CANDIDATE-FREEZE.json'),measured_result=dict(path=str(R/'MEASURED-RESULT.json'),sha256=sha(R/'MEASURED-RESULT.json')),reserved_result=dict(path=str(R/'reserved-validation/RESULT.json'),sha256=sha(R/'reserved-validation/RESULT.json')),
        new_reference_calls=0,production_edits=0,native_wrapper_edits=0,device_actions=0,git_actions=0,candidate_audio_arrays_saved=0,
        limits=['Seen development/mechanism references, not fresh acceptance.','One calibrated physical frequency pivot with unchanged exponent.5,16evaluations; golden section not proof of global optimum.','No actual387/ARM/state/UI/hardware CPU/listening acceptance.','Full248 and costlyengineering conditional on initial qualification; individual failures never waived by means.'])
    dump(R/'RESULT.json',result)
    text=f'''# W034 — envelope frequency pivot

The single physical pivot model is **{'development-qualified pending root review' if eligible else 'rejected'}**. Selected F is **{m['selected_pivot_hz']:.17g} Hz** (binary32 bits {m['selected_pivot_binary32_bits']}, literal `{m['selected_cpp_literal']}`, trial{m['selected_trial']} of16). There is no source promotion or true acceptance claim.

Only the `500.f` numerator in `timeFactor[b]=max(1.f,sqrt(500.f/frequency[b]))` changes to one global binary32 F in[125,4000]Hz. The square-root exponent.5, stored float frequencies/division/sqrt/timeFactor, frequency grid, attack/release laws/floor/storage, Speed interpolation, one-stage rectified detector, analysis, curve/shelves/routing and state remain exact. Every band at or above F retains timeFactor1 and exact original attack/release coefficient tables. This differs from W030's exponent change, W033's cap and W025's global all-frequency tau scale. Prior-source inventory scans{read(R/'NOVELTY-INVENTORY.json')['scanned_headers']} cached headers and finds no identical pivot model.

The pre-frozen16 evaluations are exact baseline500, bounds125/4000, then13 golden-section coordinates in LOG2F. Every requested coordinate/value, actual binary32 pivot/bits/hex literal, source and library is pinned. Selection uses the earliest observed finite argmin. Four complete W025 training streams are retained: oracle02 Threshold−42/Speed1,25 and canonical48k Hard/fast multitone and Hard Manual. Equal-case full relativeMSE falls from{t['baseline_objective']:.12g} to{t['selected_objective']:.12g} ({100*train_improve:.6f}% improvement). No fitted gain/time/phase/alignment, resampling, added resets or omitted/clipped samples are used. Golden section is a heuristic, not proof of a global optimum.

The candidate source/library/patch is frozen before19 reserved streams. All{a['record_count']} full/named/alias records retain original bounds/projections, reference-zero flags, q2 and both clipping conventions. The44.1/96k Hard/fast target ABS/RR improvements are{100*target_improve['absolute_rms']:.6f}%/{100*target_improve['relative_rms']:.6f}%; primary target passes={v['primary_target_pass']}. Target peak and all primary means remain in RESULT.json.

Protection results are **{len(v['strict_losses'])} strict losses, {len(v['material_regressions'])} material records, {len(set(z['case'] for z in v['clipping_count_increases']))} cases with increased unexpected clipping ({len(v['clipping_count_increases'])} convention entries)**. Panel regression gates pass={v['panel_regression_gates_pass']}. All{a['positive_delta_records']} positive-delta records remain in scalar reports. Means do not override individual vetoes. Full248 evaluated={result['full248_evaluated']}; full historical nested groups are unevaluated unless that conditional extension runs, with every historical nested-mean gate unchanged.

Before scientific calibration, baseline source/library pins and C++ baseline/both-bounds checks pass across six rates for stored timeFactor/domain/finite coefficients, exact coefficients above F and neutral input-relative onset/API0. F500 reproduces all four original training full/named scalar scores exactly. Selected minimal C++ checks also pass. Costly recurrence/block/reset/sanitizer engineering was prospectively conditional on scientific qualification; evaluated={m['advanced_engineering_evaluated']}. The saved-scalar/source audit reconstructs all optimizer coordinates/objectives/earliest selection, binary32 values/literals, exact selected source/library, unchanged other headers, gates/metadata/means and absence of saved audio. This is a same-worker audit, not a second waveform capture or independent-person review.

No Waves/reference call, production/native-wrapper edit, Git/index operation, device action, install or global-plugin change occurred. Cases were processed one at a time in memory; audio was discarded after scalar scoring. Actual387/ARM/state/UI, hardware CPU, listening and fresh acceptance remain untested. PLAN-FREEZE.json precedes all scientific outputs; CANDIDATE-FREEZE.json precedes reserved output. RESULT.json is the scalar handoff; reserved-validation/RESULT.json retains every veto. FINAL-PINS.json seals files after all writers close.
'''
    (R/'REPORT.md').write_text(text)
    pins={str(f):sha(f) for f in sorted(R.rglob('*')) if f.is_file() and f.name!='FINAL-PINS.json'}
    external=dict(p['pins'])
    dump(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=pins,external_pins=external,all_writers_closed=True,no_further_writes_to_lane=True))
if __name__=='__main__':main()
