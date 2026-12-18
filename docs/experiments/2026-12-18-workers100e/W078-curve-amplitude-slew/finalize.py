from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def write(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    result=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    minimal=read(R/'MINIMAL-ENGINEERING.json');eng=read(R/'STATIC-BLOCK-RESET.json')
    old=panel['target_means']['baseline'];new=panel['target_means']['candidate']
    outcome=dict(complete=True,worker='W078',experiment_count=1,scientific_verdict=result['verdict'],setup_failure=False,development_eligible=result['development_eligible'],true_acceptance=False,
      model='Fixed constant amplitude slew: (10^(.9)-10^(-.9))/.020 gain-units/s. First-target snap; exact original float endpoint; no case rules.',
      baseline_commit=result['baseline_commit'],engineering_pass=bool(minimal['all_pass'] and eng['all_pass']),coverage=result['coverage'],full248_evaluated=result['full248_evaluated'],partial_coverage=not result['full248_evaluated'],
      primary_target_pass=result['primary_target_pass'],panel_regression_gates_pass=result['panel_regression_gates_pass'],target_means=panel['target_means'],target_deltas={k:new[k]-old[k] for k in old},
      primary_fractional_improvement={k:1.-new[k]/old[k] for k in ['absolute_rms','relative_rms']},panel_means=panel['panel_means'],
      strict_losses=result['strict_losses'],material_regressions=result['material_regressions'],clipping_count_increases=result['clipping_count_increases'],invalid_cases=result['invalid_cases'],
      engineering=dict(first_snap_and_endpoints=True,closed_form_max_budget_fraction=minimal['closed_form_max_budget_fraction'],decimal_rate_max_relative_error=max(z['relative_error'] for z in minimal['independent_decimal_rate_checks']),static_baseline_identity_cases=eng['static_identity_cases'],event_partition_cases=eng['partition_cases'],reset_cases=eng['reset_cases']),
      no_reference_calls=True,no_production_or_git_or_device_changes=True,candidate_audio_arrays_saved=0,
      skipped='Remaining full248 and extended native387/ARM/state/UI/CPU/fresh acceptance intentionally skipped after panel rejection.' if not result['development_eligible'] else 'Root fresh/native387/ARM/state/UI and independent review required.',
      latency_scope='Zero API and impulse first signal17 at six rates; meaningful small/large continuous steps first float change on event0. Slew arrival is control transport, not host/audio delay.',
      limitations='Cached seen-development nominal CAPI only. No new reference, listening, audible identity, hardwareCPU or vendor architecture claim. Prior rejected evidence unchanged.')
    write(R/'RESULT.json',outcome)
    rows=minimal['steps']
    small={z['rate']:z['all_bands_exact_arrival_sample'] for z in rows if z['scenario']==0}
    large={z['rate']:z['all_bands_exact_arrival_sample'] for z in rows if z['scenario']==1}
    text=f'''# W078: constant amplitude Priority/Tilt curve slew

Verdict: **{result['verdict']}**. One candidate, no fit, sweep or fallback. Development eligibility is {str(result['development_eligible']).lower()}; no production acceptance is claimed.

The original normalized float target remains unchanged. First initialization snaps exactly; later amplitude state advances by at most `(10^(18/20)-10^(-18/20))/(.020*sr)` each sample and clamps to the exact original float target on arrival. The physical36dB Priority span defines the one global rate. Small continuous moves finish faster naturally. This differs from prior exponential/two-pole/fixed-duration transport and W077's DB-coordinate slew; [NOVELTY.json](NOVELTY.json) records the review.

The fixed24-stream panel replays original controls, bounds and windows, including the original near-unity0→0.3 Priority event at33487 and the3 Priority targets. Coverage: {result['coverage']['full']} full streams, {result['coverage']['original_named']} original named records, {result['coverage']['supplemental_prefix_aliases']} supplemental aliases. Strict losses: {len(result['strict_losses'])}; material records: {len(result['material_regressions'])}; clipping-count increases: {len(result['clipping_count_increases'])}. Every failure remains in [science/RESULT.json](science/RESULT.json).

Primary3 means baseline→candidate: ABS {old['absolute_rms']:.12g}→{new['absolute_rms']:.12g}; RR {old['relative_rms']:.12g}→{new['relative_rms']:.12g}; peak {old['peak_error']:.12g}→{new['peak_error']:.12g}. The>=1% ABS/RR and nonincreasing-peak target passes: {str(result['primary_target_pass']).lower()}. All panel regression/mean gates pass: {str(result['panel_regression_gates_pass']).lower()}.

Minimal engineering passes: independent80digit Decimal rate and operation-count closed-form budget, finite/noovershoot/rate checks, exact static targets/arrival/reset, meaningful small and bidirectional large continuous changes plus mid-ramp retargets at6rates. At48kHz the small0→0.3 step reaches all16 exact targets on sample {small[48000]}, and the continuous-18→+18 step on sample {large[48000]}. API latency is0 and neutral/active impulse onset stays at17. Control state first changes on the event sample0; its arrival time is not audio latency. {eng['static_identity_cases']} static baseline identities, {eng['partition_cases']} variable-block and {eng['reset_cases']} reset comparisons are exact. All24 baseline streams/scalars reproduced exactly before candidate scoring.

Full248 and extended integration/fresh/ARM checks were conditional; {outcome['skipped']} No candidate audio was retained and no Waves, Git, production source, device or existing array was changed. This is seen cached-development nominal CAPI evidence, with no sonic-identity claim.
'''
    with (R/'REPORT.md').open('x') as f:f.write(text)
    forbidden=[str(p) for p in R.rglob('*') if p.suffix in ['.npy','.f64','.wav','.flac','.aiff']]
    assert not forbidden,forbidden
    print('FINALIZED',result['verdict'],'coverage',result['coverage']['full'],'strict',len(result['strict_losses']),'material',len(result['material_regressions']),'clips',len(result['clipping_count_increases']),flush=True)
if __name__=='__main__':main()
