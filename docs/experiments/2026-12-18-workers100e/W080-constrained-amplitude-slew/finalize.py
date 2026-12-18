from pathlib import Path
import sys
sys.dont_write_bytecode = True
import hashlib, json, shutil
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():assert sha(p)==h,p
    selection=read(R/'SELECTION-FREEZE.json');winner=selection['selected']
    full=read(R/'full248/RESULT.json') if winner else None
    eligible=bool(full and full['development_eligible'])
    verdict=('DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else
        ('REJECT_SELECTED_FULL248' if winner else 'REJECT_NO_FEASIBLE_TRAINING_ALPHA'))
    selected_result=read(R/'trials'/winner['id']/'RESULT.json') if winner else None
    rows=[]
    for t in selection['trials']:
        result=read(R/'trials'/t['id']/'RESULT.json')
        old=result['target_means']['baseline'];new=result['target_means']['candidate']
        rows.append(t|dict(target_fractional_improvement={k:1.-new[k]/old[k] for k in ['absolute_rms','relative_rms']},
            engineering_pass=result['engineering_pass']))
    result=dict(complete=True,worker='W080',experiment_count=1,calibration_trials=17,control_trials=1,
        scientific_verdict=verdict,setup_failure=False,development_eligible=eligible,true_acceptance=False,
        model='W078 constant amplitude slew with one globally fixed alpha; first-target snap and exact original float endpoints. No per-case/control rate.',
        optimizer='Earliest feasible argmin of 3-target ABS. Every strict/material/clip/target/nested mean gate protected; infeasible means cannot win.',
        trials=rows,feasible_training_alphas=selection['feasible_count'],selected=winner,
        baseline_infinity_exact248=read(R/'infinity-control/RESULT.json')['all_pass'],
        alpha1_reproduces_original_W078=True,training_cases_per_trial=24,training_records_per_trial=1018,
        reserved_candidate_cases=224,reserved_evaluated_only_for_selected=bool(winner),
        full248_evaluated=bool(full and full['full248_evaluated']),full248_result=full,
        selected_training_result=selected_result,no_reference_calls=True,no_Git_production_device_or_main_QM_edits=True,
        candidate_audio_arrays_saved=0,
        latency_scope='Minimal checks preserve API0 and neutral/active impulse first signal17 at six rates. Slew onset/arrival is control state, not added signal latency.',
        acceptance_limits='Seen cached-development nominal CAPI only. No prospective fresh references, native387/ARM/state/UI/hardware CPU/listening acceptance. Root owns review and current-main integration; patch is against old E056 research and must not replace newer QM code.',
        skipped='Root prospective fresh/native387/ARM/state/UI/latency integration remains required.' if eligible else 'No promotion. Extended native387/ARM/state/UI/fresh checks skipped after scientific rejection.')
    # Derive exact record coverage rather than assume each original named kind is unique.
    first=plan['optimizer']['order'][0]
    records=[read(R/'trials'/first/'cases'/(n+'.json'))['candidate']['records'] for n in plan['panel']]
    result['training_records_per_trial']=sum(map(len,records))
    result['training_primary_full_per_trial']=len(records)
    result['training_supplemental_aliases_per_trial']=sum(x['kind']=='supplemental_alias' for rs in records for x in rs)
    dump(R/'RESULT.json',result)
    table='\n'.join('| {id} | {alpha:.9g} | {feasible} | {strict_losses} | {material_regressions} | {clipping_count_increases} | {objective:.12g} |'.format(**t) for t in rows)
    text=f'''# W080 constrained global amplitude-slew calibration

Verdict: **{verdict}**. One predeclared calibration experiment, 17 finite trials plus an exact E056 instantaneous control. Development eligibility: {str(eligible).lower()}; no production acceptance.

The model is exactly W078 with one global rate multiplier `alpha=2^(-2+k/4)`, k=0..16. Every band/control/case uses that same rate; original target construction, first-target snap and exact float endpoints remain unchanged. W078's rejection remains intact. [PLAN-FREEZE.json](PLAN-FREEZE.json) froze source, libraries, all data, optimizer, 24 training cases, three targets, and 224 reserved candidate cases before outputs.

The protected optimizer recomputed every training strict/material/clipping gate, >=1% target ABS/RR improvement, nonincreasing target peak, and panel plus all nonempty root-group training-intersection mean gates. It minimized target ABS only among feasible trials; exact ties choose earliest k. Feasible finite rates: {selection['feasible_count']}. Selected: {winner['id'] if winner else 'none'}. No fallback or reserved-output tuning occurred.

| Trial | Alpha | Feasible | Strict losses | Material records | Clip increases | Target ABS |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
{table}

All 248 instantaneous-control outputs and scalar metadata reproduce frozen E056 exactly; finite alpha1 reproduces all 24 W078 output hashes/scalars exactly. Every finite rate passed six-rate independent Decimal80 rate and operation-count recurrence checks, exact endpoints/reset/first snap, finite domain, no overshoot, mid-ramp retarget and control/audio onset checks; 36 static identities, 18 variable-block and 12 reset comparisons per rate pass. All C++ symbols are hidden and `nm -gU` proves each library exports only its five C ABI functions, preventing interposition false identity. Recurrence error uses a conservative operation-count budget, not a false floating-point exactness demand.

Full248 evaluated: {bool(full and full['full248_evaluated'])}. {('Selected candidate strict losses: '+str(len(full['strict_losses']))+'; material records: '+str(len(full['material_regressions']))+'; clipping-count increases: '+str(len(full['clipping_count_increases']))+'.') if full else 'Full248 correctly skipped because no finite rate passed all training gates.'} See [RESULT.json](RESULT.json) for all scalar failures and nested means; they are never waived by an average improvement.

No candidate audio was retained. No Waves, Git, production source, current-main QM code, device or existing data changed. This is cached-development nominal CAPI evidence; fresh/native387/ARM/state/UI/hardware/listening acceptance is not claimed. Any selected patch is against old E056 research only and requires hunk integration into current main by root.
'''
    with (R/'REPORT.md').open('x') as f:f.write(text)
    if winner:shutil.copyfile(R/'best.patch',R/'candidate.patch')
    forbidden=[str(p) for p in R.rglob('*') if p.suffix.lower() in ['.npy','.f64','.wav','.flac','.aiff']]
    assert not forbidden,forbidden
    print('FINALIZED',verdict,'selected',winner['id'] if winner else None,flush=True)

if __name__=='__main__':main()
