from pathlib import Path
import sys
sys.dont_write_bytecode=True
import ast, datetime, hashlib, json

R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    result=read(R/'MEASURED-RESULT.json')
    audit=read(R/'AUDIT.json');assert audit['passed']
    training=read(R/'TRAINING-RESULT.json')
    plan=read(R/'PLAN-FREEZE.json')
    result['saved_scalar_source_audit_pass']=True
    result['audit_sha256']=sha(R/'AUDIT.json')
    with (R/'RESULT.json').open('x') as f:
        f.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    panel=result['validation'];tm=panel['target_means']
    def improvement(key):
        return 100*(1.-tm['candidate'][key]/tm['baseline'][key])
    best=training['training_trace'][training['selected_trial']]
    table=['| Trial | beta | gamma | Relative-MSE objective | Feasible | Strict | Material | Clip entries | Mean vetoes |',
           '|---:|---:|---:|---:|:---:|---:|---:|---:|---:|']
    for t in training['training_trace']:
        reasons=t['infeasible_reasons']
        table.append('| '+ ' | '.join([str(t['trial']),format(t['beta'],'.12g'),format(t['gamma'],'.12g'),format(t['objective'],'.12g'),
            str(t['feasible']),str(len(reasons['strict_losses'])),str(len(reasons['material_regressions'])),
            str(len(reasons['clipping_count_increases'])),str(len(reasons['mean_protection_failures']))])+' |')
    (R/'TRIALS.md').write_text('\n'.join(table)+'\n\nAll detailed per-record vetoes are retained in each trials/Txx/TRAINING.json and TRAINING-RESULT.json.\n')
    description='The exact baseline won, so this design found **no useful improvement**.' if training['baseline_winner'] else 'The best feasible training candidate did not qualify for promotion.'
    report=f'''# W041 — constrained capped LF/release calibration

**{result['verdict']}**. {description} Selected trial {best['trial']}: beta={best['beta']:.17g}, gamma={best['gamma']:.17g}. Development eligible={result['development_eligible']}; true acceptance=False.

One global parameter pair defines timeFactor=min(M,max(1,(500/f)^beta)), beta in[.5,1.5], with M the original lowest-band float sqrt factor; releaseTau=max(10,2*Speed)*timeFactor*gamma, gamma in[1,2]. Gamma multiplies outside the floor. Attack changes only through LF shape. beta=.5 retains exact original sqrt source and gamma1 original release source, so baseline(.5,1) is exact E056 source/library. All other headers and controls/state/routing remain unchanged; no selectors, new state, FIFO or latency.

All33 prospectively frozen positions completed:9Cartesian,12wide Halton and12near Halton. These are trials in one calibration, not33workers. The five training cases are W025's four plus guard-auto-hard-r088200. The full-stereo equal-case relative-MSE objective was minimized only among feasible trials; strict/material/clip/mean protections veto independently. Feasible trial IDs: {training['feasible_trials']}. Infeasible IDs: {training['infeasible_trials']}. Every trial and exact per-record reason remains in TRAINING-RESULT.json and trials/Txx/TRAINING.json; TRIALS.md is a compact index. Baseline objective={training['baseline_objective']:.12g}; selected={training['selected_objective']:.12g}; reduction={100*training['objective_improvement_fraction']:.8f}%. No adaptive trial, retuning or fallback followed reserved outputs.

The winner was source/library/parameter frozen before all18 reserved cases: default19 union W003 three rate analogues minus three canonical training streams. The two reserved44.1/96k Hard/fast targets improve ABS/RR by {improvement('absolute_rms'):.8f}%/{improvement('relative_rms'):.8f}%; the >=1% target passes={panel['primary_target_pass']}. Reserved regression gates pass={panel['panel_regression_gates_pass']}: {len(panel['strict_losses'])} strict losses, {len(panel['material_regressions'])} material records, {len(panel['clipping_count_increases'])} clipping convention entries. q2 and both limiting guards remain represented across training/reserved; original windows/aliases/reference-zero flags are retained. Baselinewinning protections do not constitute a useful model pass.

Coverage:165 training trial-stream evaluations across5 unique streams; {panel['coverage']['full']} reserved full streams, {panel['coverage']['original_named']} original named records and {panel['coverage']['supplemental_prefix_aliases']} supplemental aliases. Advanced normal/sanitizer engineering evaluated={result['advanced_engineering_evaluated']}; full248 evaluated={result['full248_evaluated']}, both conditional on useful scientific qualification. Four model-domain corners and selected candidate pass six-rate16x400 coefficient/domain/formula and neutral input-relative onset/API0 checks. The exact baseline reproduces all five original training scalar scores. AUDIT.json independently recomputes saved scalar gates, means, source changes and earliest feasible selection; this is same-worker review, not independent reference capture.

No Waves/plugin/reference load, production/native-wrapper/Git/device edit, deployment, new audio array or output corpus occurred. Candidate outputs were scored casewise in memory and discarded. Cached references are seen development; fresh/native387/ARM/state/UI/hardwareCPU/listening acceptance remains untested. PLAN-FREEZE.json pins the fixed experiment before scientific output, CANDIDATE-FREEZE.json pins the winner before reserved output, FINAL-PINS.json seals all closed files.
'''
    (R/'REPORT.md').write_text(report)
    print('W041_FINALIZED',result['verdict'],flush=True)


if __name__=='__main__':
    ast.parse(Path(__file__).read_text())
    main()
