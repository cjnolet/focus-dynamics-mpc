from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value,indent=2,allow_nan=False)+'\n')

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():
        assert sha(p)==h,p
    science=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    minimal=read(R/'MINIMAL-ENGINEERING.json');eng=read(R/'STATIC-BLOCK-RESET.json')
    old,new=panel['target_means']['baseline'],panel['target_means']['candidate']
    result=dict(complete=True,worker='W084',experiment_count=1,scientific_verdict=science['verdict'],setup_failure=False,
      development_eligible=science['development_eligible'],true_acceptance=False,
      model='Fixed1800dB/s RAW Priority perband transport BEFORE current instantaneous Tilt and original float global normalization; first/discrete snap; exact original endpoint; event-sample update; no FIFO.',
      baseline_commit=science['baseline_commit'],engineering_pass=bool(minimal['all_pass'] and eng['all_pass']),coverage=science['coverage'],
      full248_evaluated=science['full248_evaluated'],partial_coverage=not science['full248_evaluated'],
      primary_target_pass=science['primary_target_pass'],panel_regression_gates_pass=science['panel_regression_gates_pass'],
      target_means=panel['target_means'],primary_fractional_improvement={k:1-new[k]/old[k] for k in ['absolute_rms','relative_rms']},panel_means=panel['panel_means'],
      strict_losses=science['strict_losses'],material_regressions=science['material_regressions'],clipping_count_increases=science['clipping_count_increases'],invalid_cases=science['invalid_cases'],
      no_reference_calls=True,no_production_or_git_or_device_changes=True,candidate_audio_arrays_saved=0,
      latency_scope='API0 and first impulse signal sample17 at six rates. State responds on event sample0. Rate-limited control timing is causal envelope phase, not a signal or host FIFO delay.',
      skipped='Full248 and extended native387/ARM/state/UI/CPU/fresh checks conditional and skipped after panel rejection.' if not science['development_eligible'] else 'Root independent fresh/native387/ARM/state/UI acceptance remains required.',
      limitations='Seen cached-development nominal CAPI only. No vendor architecture, listening, audible identity, hardware CPU, independent fresh acceptance or actual387 wrapper claim. Prior failures remain frozen; no fallback/sweep.')
    dump(R/'RESULT.json',result)
    report=f'''# W084: raw Priority slew before normalization

Verdict: **{science['verdict']}**; development eligible: {str(science['development_eligible']).lower()}. One frozen candidate, no fit, sweep or fallback.

The unchanged raw Bell/shelf Priority dB shape moves by at most1800/rate dB per sample. Current Tilt is instantaneous. The original float combined-energy/tilt-reference/global normalization is recomputed from current raw Priority only during travel; the original float endpoint path is exact when settled. First initialization and discrete shape/enable changes snap. No queue or audio FIFO. This differs from prior whole normalized-curve transport; the original W073/W076/W077/W078/W080/W081 rejections remain intact.

Measured {science['coverage']['full']} full streams, {science['coverage']['original_named']} original named records and {science['coverage']['supplemental_prefix_aliases']} supplemental aliases on the identical W07324 panel. Strict losses: {len(science['strict_losses'])}; material records: {len(science['material_regressions'])}; clipping count increases: {len(science['clipping_count_increases'])}. Primary3 ABS {old['absolute_rms']:.12g}→{new['absolute_rms']:.12g}, RR {old['relative_rms']:.12g}→{new['relative_rms']:.12g}, peak {old['peak_error']:.12g}→{new['peak_error']:.12g}. >=1% ABS/RR with nonincreasing peak: {str(science['primary_target_pass']).lower()}; panel regression gates: {str(science['panel_regression_gates_pass']).lower()}.

Minimal engineering passes at six rates: original raw targets, first/discrete snaps, exact endpoint, independent normalization and signed-slope/closed-form checks under frozen distinct numeric budgets, domain/reset/empty/API0/impulse onset17. {eng['static_identity_cases']} static and {eng['tilt_only_identity_cases']} Tilt-only baseline streams are bit-exact; {eng['partition_cases']} variable-block and {eng['reset_cases']} reset comparisons are exact. All24 saved current-baseline arrays/scalars reproduce exactly. Raw Priority state starts moving on event sample0; causal control settling is separate from signal latency.

{result['skipped']} Candidate audio was discarded casewise. No Waves loads, reference calls, production/worktree/Git/device/source changes or new audio arrays. This is nominal CAPI cached-development evidence; fresh/native387/ARM/state/UI/hardware/listening/sonic identity acceptance is not claimed. The patch is a research hunk against E056; root must preserve newer main QuickMatch and387-wrapper code during any integration.
'''
    with (R/'REPORT.md').open('x') as f:
        f.write(report)
    forbidden=[str(p) for p in R.rglob('*') if p.suffix in ['.npy','.f64','.wav','.flac','.aiff']]
    assert not forbidden,forbidden
    files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
    dump(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed_before_seal=True,source_and_plan_pins_reverified=True,candidate_audio_saved=0,files=files))
    print('SEALED',sha(R/'FINAL-PINS.json'),'strict',len(science['strict_losses']),'material',len(science['material_regressions']),'clips',len(science['clipping_count_increases']))

if __name__=='__main__':
    main()
