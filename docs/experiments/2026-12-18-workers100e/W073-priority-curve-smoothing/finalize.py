from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())

def write(p,value):
    with Path(p).open('x') as f:
        f.write(json.dumps(value,indent=2,allow_nan=False)+'\n')

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():
        assert sha(p)==h,p
    result=read(R/'science/RESULT.json');panel=read(R/'science/PANEL.json')
    minimal=read(R/'MINIMAL-ENGINEERING.json');eng=read(R/'STATIC-BLOCK-RESET.json')
    old=panel['target_means']['baseline'];new=panel['target_means']['candidate']
    delta={k:new[k]-old[k] for k in old}
    summary=dict(complete=True,worker='W073',experiment_count=1,scientific_verdict=result['verdict'],development_eligible=result['development_eligible'],true_acceptance=False,
        model='Two cascaded10ms amplitude target poles; first-target snap; same-event update before unchanged gain law.',
        baseline_commit=result['baseline_commit'],engineering_pass=bool(minimal['all_pass'] and eng['all_pass']),
        coverage=result['coverage'],full248_evaluated=result['full248_evaluated'],partial_coverage=not result['full248_evaluated'],
        primary_target_pass=result['primary_target_pass'],panel_regression_gates_pass=result['panel_regression_gates_pass'],
        target_means=panel['target_means'],target_deltas=delta,primary_fractional_improvement={k:1.-new[k]/old[k] for k in ['absolute_rms','relative_rms']},panel_means=panel['panel_means'],
        strict_losses=result['strict_losses'],material_regressions=result['material_regressions'],clipping_count_increases=result['clipping_count_increases'],invalid_cases=result['invalid_cases'],
        no_reference_calls=True,no_production_or_git_or_device_changes=True,candidate_audio_arrays_saved=0,
        skipped='Remaining full248 conditional evaluation and extended native387/ARM/state/UI/CPU/fresh tests are intentionally skipped after panel rejection.' if not result['development_eligible'] else 'Root fresh/native387/ARM/state/UI/latency and independent review still required.',
        latency_scope='API zero and signal impulse onset17 unchanged at six rates. The curve has a causal two-pole response starting event sample0; its63.2% crossing is control-envelope phase, not host or audioFIFO delay.',
        limitations='Seen cached-development nominal CAPI only; no fresh reference, listening, audible identity, hardwareCPU or vendor architecture claim. Past one-pole failures retained.')
    write(R/'RESULT.json',summary)
    text=f'''# W073: two-pole Priority/Tilt curve transport

Verdict: **{result['verdict']}**. One fixed candidate, no fit, sweep or fallback. Development eligibility is {str(result['development_eligible']).lower()}; no production acceptance is claimed.

The candidate preserves the exact normalized curve target and snaps both states to the first actual target. Later changes pass through two causal amplitude poles, each10ms, updated in sequence before the original gain law. This differs in order and step slope from the previously rejected one-pole amplitude/dB20ms models. [NOVELTY.json](NOVELTY.json) retains that history and the scoped search.

The fixed24-stream panel includes the default19 and added coherent Priority/Tilt, shape, joint and frequency/enable guards. Measured coverage: {result['coverage']['full']} full streams, {result['coverage']['original_named']} original named records, {result['coverage']['supplemental_prefix_aliases']} supplemental aliases. Strict losses: {len(result['strict_losses'])}; material records: {len(result['material_regressions'])}; clipping-count increases: {len(result['clipping_count_increases'])}. All failed records remain in [science/RESULT.json](science/RESULT.json).

Primary3 target means (baseline → candidate): ABS {old['absolute_rms']:.12g} → {new['absolute_rms']:.12g}; RR {old['relative_rms']:.12g} → {new['relative_rms']:.12g}; peak {old['peak_error']:.12g} → {new['peak_error']:.12g}. The>=1% ABS/RR plus nonincreasing-peak target passes: {str(result['primary_target_pass']).lower()}. All required panel regression/mean gates pass: {str(result['panel_regression_gates_pass']).lower()}.

Minimal engineering passes: first-target snap/reset/domain and independent affine/closed-form checks at six rates; {eng['static_identity_cases']} initial-static baseline identities, {eng['partition_cases']} event/block comparisons and {eng['reset_cases']} reset comparisons are exact. The24 current-baseline arrays and all scalar records reproduce exactly before candidate scoring. Independent-oracle tolerances were frozen before outputs and actual errors are retained in MINIMAL-ENGINEERING.json.

API latency remains0; neutral and active impulses first emerge on their original sample17 at six rates. Curve float state starts changing on event sample0 in the large-step probe. The reported curve response crossing is causal control smoothing, not signal delay. No queue or audioFIFO was added.

Full248 and extended integration/fresh/ARM tests were conditional and are skipped after rejection. All candidate audio was discarded casewise; no Waves loads, Git/source promotion, hardware action or saved-corpus edits occurred. This is cached-development nominal CAPI evidence, with no listening or sonic-identity claim.
'''
    with (R/'REPORT.md').open('x') as f:f.write(text)
    forbidden=[str(p) for p in R.rglob('*') if p.suffix in ['.npy','.f64','.wav','.flac','.aiff']]
    assert not forbidden,forbidden
    files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
    write(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed_before_seal=True,files=files,source_and_plan_pins_reverified=True,candidate_audio_saved=0))
    print('SEALED',sha(R/'FINAL-PINS.json'),'coverage',result['coverage']['full'],'strict',len(result['strict_losses']),'material',len(result['material_regressions']),'clips',len(result['clipping_count_increases']))

if __name__=='__main__':main()
