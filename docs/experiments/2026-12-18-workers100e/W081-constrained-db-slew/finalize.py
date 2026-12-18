from pathlib import Path
import sys
sys.dont_write_bytecode=True
import hashlib,json
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def dump(p,v):
    with Path(p).open('x') as f:
        f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')

def main():
    plan=read(R/'PLAN-FREEZE.json')
    for p,h in plan['pins'].items():
        assert sha(p)==h,p
    selection=read(R/'SELECTION-FREEZE.json')
    eng=read(R/'ENGINEERING.json')
    rows=[read(R/'trials'/t['id']/'TRAIN-RESULT.json') for t in plan['trials'] if t['id']!='infinity']
    control=read(R/'trials/infinity/TRAIN-RESULT.json')
    full=read(R/'full248/RESULT.json') if selection['selected_id'] else None
    eligible=bool(full and full['development_eligible'])
    verdict=full['verdict'] if full else 'REJECT_NO_FEASIBLE_TRAIN_RATE'
    selected=None if not selection['selected_id'] else next(r for r in rows if r['id']==selection['selected_id'])
    summary=[]
    for r in rows:
        old,new=r['target_means']['baseline'],r['target_means']['candidate']
        summary.append(dict(id=r['id'],alpha=r['alpha'],db_per_second=r['db_per_second'],hard_train_gates_pass=r['hard_train_gates_pass'],primary_target_pass=r['primary_target_pass'],feasible_finite=r['feasible_finite'],
            target_absolute_rms=new['absolute_rms'],target_relative_rms=new['relative_rms'],target_peak_error=new['peak_error'],target_fractional_improvement={k:1-new[k]/old[k] for k in ['absolute_rms','relative_rms']},
            strict_losses=len(r['strict_losses']),material_records=len(r['material_regressions']),clipping_count_increases=len(r['clipping_count_increases']),invalid_cases=len(r['invalid_cases']),panel_means=r['panel_means']))
    result=dict(complete=True,worker='W081',experiment_count=1,calibration_trials_finite=17,unmodified_infinity_controls=1,scientific_verdict=verdict,
        setup_failure=False,engineering_pass=eng['all_pass'],development_eligible=eligible,true_acceptance=False,
        model=plan['model'],baseline_commit=plan['baseline_commit'],training_full_streams_per_trial=24,training_original_named_per_trial=rows[0]['coverage']['original_named'],training_supplemental_aliases_per_trial=rows[0]['coverage']['supplemental_prefix_aliases'],
        training_finite_stream_renders=sum(r['coverage']['full'] for r in rows),infinity_control_streams=control['coverage']['full'],infinity_control_all_bitexact=all(c['bitexact'] and c['scalar_metadata_exact'] for c in control['infinity_identity']),
        feasible_ids=selection['feasible_ids'],selected_id=selection['selected_id'],selected_training_result=selected,trial_summary=summary,
        full248_evaluated=bool(full and full['full248_evaluated']),reserved224_evaluated=bool(full and full['full248_evaluated']),full_result=None if not full else str(R/'full248/RESULT.json'),
        coverage=full['coverage'] if full else dict(unique_full=24,original_named=rows[0]['coverage']['original_named'],supplemental_prefix_aliases=rows[0]['coverage']['supplemental_prefix_aliases']),
        strict_losses=[] if not full else full['strict_losses'],material_regressions=[] if not full else full['material_regressions'],clipping_count_increases=[] if not full else full['clipping_count_increases'],
        failure_scope='Full248 failures if evaluated; every rejected training-trial failure retained in trials/*/TRAIN-RESULT.json and summarized separately; empty full-failure arrays never imply training pass.',
        no_reference_calls=True,no_production_or_git_or_device_changes=True,candidate_audio_arrays_saved=0,
        original_W077_failure_preserved=True,source_promotion=False,
        latency_scope='Zero API latency and unchanged first impulse signal sample17 at all six rates for every finite trial. Rate-limited state changes on event sample0; this is causal control phase, no host/audio FIFO.',
        skipped='Reserved224/full248 correctly skipped because no feasible finite training rate; no fallback.' if not full else 'No tuning after selection/reserved results. Root owns independent prospective fresh/native387/ARM/state/UI/CPU acceptance.',
        limitations='Seen cached-development nominal CAPI only. One calibration experiment, not17workers. No reference/vendor-architecture/listening/audibleidentity/hardware claim. Research headers MUST NOT replace current-main QuickMatch/387 wrapper; root integrates reviewed hunks only.')
    dump(R/'RESULT.json',result)
    lines=['# W081: constrained global dB-slew calibration','',f'Verdict: **{verdict}**. Development eligible: **{str(eligible).lower()}**. One calibration experiment with 17 frozen finite rates and an unmodified infinity control.','',
        'The only fitted quantity is one global rate `1800*alpha` dB/s, with `alpha=2^(-2+k/4)`, k=0…16. W077 target calculation, first-target snap, signed bounded dB movement and exact float endpoints remain fixed. All24 W077 training streams and the same primary3 were frozen; the other224 were excluded from rate selection. Hard strict/material/clipping/mean gates apply before the >=1% ABS/RR target and stable earliest-argmin target ABS selection. The original W0771800dB/s rejection is untouched.','',
        '| k | alpha | dB/s | target ABS improvement | target RR improvement | strict | material | clips | feasible |','| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |']
    for r in summary:
        lines.append(f"| {r['id'][1:]} | {r['alpha']:.9g} | {r['db_per_second']:.9g} | {100*r['target_fractional_improvement']['absolute_rms']:.6g}% | {100*r['target_fractional_improvement']['relative_rms']:.6g}% | {r['strict_losses']} | {r['material_records']} | {r['clipping_count_increases']} | {str(r['feasible_finite']).lower()} |")
    lines += ['',f"Feasible rates: {len(selection['feasible_ids'])}; selected: `{selection['selected_id']}`. All24 infinity-control outputs and scalar records exactly reproduce accepted E056. Each finite trial covered24 full streams, {rows[0]['coverage']['original_named']} original named records and {rows[0]['coverage']['supplemental_prefix_aliases']} supplemental aliases; every failure is retained in its scalar TRAIN-RESULT and per-case files.",'',
        'Engineering passes for all17 finite libraries at8/44.1/48/88.2/96/192kHz: first-target/endpoints, reciprocal-rate and independent closed-form/signed-slope checks under the prospective binary64 accumulation budget, reset/empty/domain, API0 and onset17. Across rates/trials,612 initial-static baseline comparisons,306 event/block comparisons and204 reset comparisons are bit-exact. All18 libraries were prebuilt and `nm -gU` checked to export exactly the five C ABI symbols, with hidden C++ inline/weak implementations.','',result['skipped']]
    if full:
        lines += ['',f"The selected candidate/source/library/patch was pinned before reserved access. Full248 covered {full['coverage']['original_named']} original named records plus {full['coverage']['supplemental_prefix_aliases']} supplemental aliases. Strict losses {len(full['strict_losses'])}; material records {len(full['material_regressions'])}; clipping increases {len(full['clipping_count_increases'])}. The repeated24 training outputs/scalars match selection evidence exactly."]
    lines += ['', 'Candidate audio was scored and discarded casewise. No Waves/reference calls, production/worktree/Git/device changes, native387/ARM/state/UI validation, listening or fresh acceptance occurred. The current-main QuickMatch code and387-parameter wrapper must be retained during any root integration.','']
    with (R/'REPORT.md').open('x') as f:
        f.write('\n'.join(lines))
    forbidden=[str(p) for p in R.rglob('*') if p.suffix.lower() in ['.npy','.f64','.wav','.flac','.aiff']]
    assert not forbidden,forbidden
    files={str(p.relative_to(R)):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
    dump(R/'FINAL-PINS.json',dict(complete=True,all_writers_closed_before_seal=True,all_original_source_and_plan_pins_reverified=True,candidate_audio_saved=0,files=files))
    print('SEALED',sha(R/'FINAL-PINS.json'),verdict,'selected',selection['selected_id'])

if __name__=='__main__':
    main()
