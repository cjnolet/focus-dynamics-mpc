from pathlib import Path
import sys
sys.dont_write_bytecode = True
import datetime, hashlib, json
R=Path(__file__).resolve().parent
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,v):
    with Path(p).open('x') as f:f.write(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
    plan=read(R/'PLAN-FREEZE.json');t=read(R/'TRAINING-RESULT.json');a=read(R/'AUDIT.json')
    m=read(R/'MEASURED-RESULT.json');v=read(Path(m['validation_folder'])/'RESULT.json')
    p=read(Path(m['validation_folder'])/'PANEL.json');e=read(R/'ENGINEERING-RESULT.json')
    assert a['passed'] and m['complete']
    train_fraction=1.-t['selected_objective']/t['baseline_objective']
    target_fraction={k:1.-p['target_means']['candidate'][k]/p['target_means']['baseline'][k]
                     for k in ['absolute_rms','relative_rms','peak_error']}
    eligible=v['development_eligible']
    result=dict(complete=True,worker='W025',experiment_count=1,
        verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else 'REJECT_COMMON_ENVELOPE_TIME_SCALE_CALIBRATION',
        scientific_failure=not eligible,setup_failure=False,partial_coverage=not v['full248_evaluated'],
        development_eligible=eligible,true_acceptance=False,baseline_commit=plan['baseline_commit'],
        model='One global multiplier on BOTH physical attack and release tau; alpha outside release floor; original state law/float tables/interpolation unchanged.',
        calibration=dict(evaluations=t['evaluations'],selected_trial=t['selected_trial'],selected_alpha=t['selected_alpha'],
            objective='Equal-weight mean of4 full-stereo relativeMSE(errorenergy/referenceenergy)',
            baseline=t['baseline_objective'],candidate=t['selected_objective'],fraction_improved=train_fraction,
            weak_identifiability=t['weak_identifiability'],global_optimum_proven=False),
        prospective_target=dict(cases=plan['reserved_target_cases'],passed=v['primary_target_pass'],
            means=p['target_means'],fractions_improved=target_fraction),
        validation=dict(coverage=v['coverage'],total_records=a['reserved_records'],stereo_frames=a['reserved_stereo_frames'],
            zero_reference_records=a['zero_reference_records'],strict_losses=a['strict_losses'],
            material_records=a['material_records'],material_supplemental_aliases=a['material_supplemental_aliases'],
            clipping_count_entries=a['clipping_count_entries'],clipping_count_cases=a['clipping_count_cases'],
            positive_delta_records=a['positive_delta_records'],panel_means=p['panel_means'],
            panel_regression_gates_pass=v['panel_regression_gates_pass'],full248_evaluated=v['full248_evaluated'],
            authoritative_result=str(Path(m['validation_folder'])/'RESULT.json')),
        engineering_all_pass=e['all_pass'],saved_scalar_source_audit_pass=a['passed'],
        no_audio_arrays_saved=True,new_reference_queries=0,production_edits=0,native_wrapper_edits=0,git_actions=0,device_actions=0,
        caveats=['Previously seen development references; not independent fresh acceptance.',
            'One calibration experiment with16 evaluations, not16 workers.',
            'Same-worker scalar/source audit, not independent-person review or waveform rerender.',
            'No native387/ARM/state/UI/hardwareCPU/listening validation or audible identity claim.',
            'Common physical tau ratio is preserved; rectifier steady response can still change.',
            'Unscoped CAPI FP execution matches frozen baseline; actual-native FP environment remains separate.'],
        plan_sha256=sha(R/'PLAN-FREEZE.json'),candidate_freeze_sha256=sha(R/'CANDIDATE-FREEZE.json'))
    dump(R/'RESULT.json',result)
    verdict='rejected' if not eligible else 'a development qualifier requiring root acceptance'
    lines=[
        '# W025 — common envelope time-scale calibration','',
        f'The registered single-parameter model is **{verdict}**. The selected global physical time-scale is **{t["selected_alpha"]:.17g}**, trial{t["selected_trial"]} of16. There is no source promotion or true acceptance claim.','',
        'Only the two coefficient-table preparation expressions change: attackTau=Speed×timeFactor×alpha and releaseTau=max(10,2×Speed)×timeFactor×alpha. Alpha is outside the release floor. Original float coefficient storage, Speed interpolation, one-stage absolute-amplitude detector and all other DSP stay unchanged. The physical release/attack tau ratio is preserved; this does not guarantee unchanged rectifier steady response. Alpha1 uses the exact original source and byte-identical immutable current-main library.','',
        f'The prospectively frozen objective is equal-case mean full-stereo relative MSE over four48k streams: oracle02 MID-only Threshold−42 at Speed1/25, Hard/fast multitone, and Hard Manual automation. All16 evaluations completed: baseline1, bounds0.5/4, then13 fixed golden-section evaluations. The objective falls from{t["baseline_objective"]:.12g} to{t["selected_objective"]:.12g} ({100*train_fraction:.6f}% improvement). Golden section is a fixed-budget heuristic, not proof of a global optimum. No fitted gain, phase, shift, resampling, omitted samples or per-case model is used.','',
        f'The default19 union the three W003 analogues has21 unique streams; removing the two canonical training streams leaves19 reserved. Targets are only the reserved44.1/96k analogues; q2 and both strong-limiting guards remain. All{a["reserved_records"]} scalar full/named/alias records retain original bounds, projections, reference-zero flags and both clipping conventions. Target ABS/RR improvements are{100*target_fraction["absolute_rms"]:.6f}%/{100*target_fraction["relative_rms"]:.6f}%; the frozen target result is{v["primary_target_pass"]}.','',
        f'Protection results: **{a["strict_losses"]} strict losses, {a["material_records"]} material records, {a["clipping_count_cases"]} cases with increased unexpected clipping ({a["clipping_count_entries"]} convention entries)**. Panel regression gates pass={v["panel_regression_gates_pass"]}. All{a["positive_delta_records"]} positive-delta records remain recorded. Full248 evaluated={v["full248_evaluated"]}; means do not override individual vetoes.','',
        'Engineering normal and ASan+UBSan validate all16×400 attack/release tables over six rates, coefficient range/monotonicity/interpolation, physical tau-ratio identity, closed-form recurrence samples, fixed/single/irregular blocks, reset, Threshold0 neutrality and signal onset/API0. The original Live dynamics, controls and stability tests also run in both modes; an80-digit Decimal formula independently checks sparse stored coefficients. Detailed counts/errors are in ENGINEERING-RESULT.json. Alpha1 reproduces all four original training full/named scalar scores exactly.','',
        'The saved-scalar/source audit independently reconstructs the16 optimizer positions, objective and selected source/library; checks every gate/reference flag and fsum means; and confirms no saved candidate audio. This is a same-worker audit, not a second waveform capture or independent-person scientific review. One draft path-resolution setup error was corrected before the scientific freeze and retained in PREFLIGHT-SETUP-NOTE.json.','',
        'No Waves/reference call, production/native-wrapper edit, Git/index action, device action, install or global-plugin change occurred. All audio was processed one case at a time in memory and discarded after scalar scoring. References are seen development/mechanism data; no fresh acceptance, actual387/ARM/state/UI, hardware CPU, listening or audible identity was tested.','',
        f'PLAN-FREEZE.json SHA `{sha(R/"PLAN-FREEZE.json")}` precedes all candidate outputs. CANDIDATE-FREEZE.json pins the one chosen model before reserved outputs. RESULT.json is the scalar handoff; reserved-validation/RESULT.json retains every veto and per-case JSON; FINAL-PINS.json seals local/external dependencies after writers close.','']
    (R/'REPORT.md').write_text('\n'.join(lines))
    for pins in [plan['pins'],read(R/'CANDIDATE-FREEZE.json')['pins']]:
        for path,h in pins.items():assert sha(path)==h,path
    local={str(q):sha(q) for q in sorted(R.rglob('*')) if q.is_file() and q.name!='FINAL-PINS.json'}
    dump(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        local_files=local,external_pins=plan['pins'],all_writers_closed_before_seal=True,
        candidate_audio_arrays_saved=0,production_changes=0))
if __name__=='__main__':main()
