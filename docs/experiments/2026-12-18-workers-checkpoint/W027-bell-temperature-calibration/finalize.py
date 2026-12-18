from pathlib import Path
import sys
sys.dont_write_bytecode = True
import datetime, hashlib, json, math
import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0,str(ROOT))
import common as C
read,dump,sha = C.read,C.dump,C.sha


def main():
    plan = read(R/'PLAN-FREEZE.json')
    train = read(R/'TRAINING-RESULT.json')
    measured = read(R/'MEASURED-RESULT.json')
    validation = read(R/'reserved-validation/RESULT.json')
    panel = read(R/'reserved-validation/PANEL.json')
    rows = {n:read(q['path']) for n,q in validation['cases'].items()}
    # Same-worker separate scalar reconstruction: no new waveform/reference load.
    trace = train['training_trace']
    assert len(trace)==16
    actual_T = [r['temperature'] for r in trace]
    expected_T = [plan['baseline_temperature'],10.,40.]
    a,b = 10.,40.
    phi = (math.sqrt(5.)-1.)/2.
    c,d = b-phi*(b-a),a+phi*(b-a)
    expected_T += [c,d]
    fc,fd = trace[3]['objective'],trace[4]['objective']
    for ix in range(5,16):
        if fc<=fd:
            b,d,fd = d,c,fc
            c = b-phi*(b-a)
            expected_T.append(c)
            fc = trace[ix]['objective']
        else:
            a,c,fc = c,d,fd
            d = a+phi*(b-a)
            expected_T.append(d)
            fd = trace[ix]['objective']
    assert actual_T==expected_T
    for t in trace:
        expected = math.fsum(q['error_energy']/q['reference_energy'] for q in t['cases'])/len(t['cases'])
        assert expected==t['objective']
        assert t['represented_binary32_temperature']==float(np.float32(t['temperature']))
    best = min(trace,key=lambda t:(t['objective'],abs(t['temperature']-plan['baseline_temperature']),t['trial']))
    assert best['trial']==train['selected_trial']
    strict = material = clips = positive = zero = records = frames = aliases = 0
    clip_cases = []
    strict_cases = []
    material_cases = []
    for name,row in rows.items():
        assert sha(validation['cases'][name]['path'])==validation['cases'][name]['sha256']
        frames += row['baseline']['records'][0]['bounds'][1]
        check = C.compare(row['baseline'],row['candidate'],name)
        assert check==row['checks']
        strict += len(check['strict_losses'])
        material += len(check['material_regressions'])
        clips += len(check['clipping_count_increases'])
        if check['clipping_count_increases']:clip_cases.append(name)
        if check['strict_losses']:strict_cases.append(name)
        if check['material_regressions']:material_cases.append(name)
        for old,new in zip(row['baseline']['records'],row['candidate']['records']):
            records += 1
            aliases += new['kind']=='supplemental_alias'
            zero += new['reference_zero_energy']
            assert old['reference_zero_energy']==new['reference_zero_energy']
            assert old['relative_rms_defined']==new['relative_rms_defined']
            positive += any(new[k]>old[k] for k in ['absolute_rms','relative_rms','peak_error'])
    assert strict==len(validation['strict_losses'])
    assert material==len(validation['material_regressions'])
    assert clips==len(validation['clipping_count_increases'])
    pm=C.means(rows,plan['reserved_panel'])
    tm=C.means(rows,plan['reserved_target_cases'])
    assert pm==panel['panel_means'] and tm==panel['target_means']
    no_audio = not any(p.suffix in ['.npy','.f64','.f32','.wav','.aiff','.flac'] for p in R.rglob('*') if p.is_file())
    assert no_audio
    for pins in [plan['pins'],read(R/'CANDIDATE-FREEZE.json')['pins']]:
        for path,h in pins.items():assert sha(path)==h,path
    audit=dict(complete=True,passed=True,kind='Same-worker separate scalar/optimizer/source reconstruction; not independent-person waveform acceptance.',
        optimizer_positions_exact=True,training_objectives_exact=True,selection_exact=True,
        original_baseline_training_scores_exact=all(q['exact_original_baseline_scalar_score'] for q in trace[0]['cases']),
        all_gate_decisions_exact=True,primary_means_exact=True,reference_zero_flags_preserved=True,
        reserved_full_streams=len(rows),reserved_records=records,stereo_frames=frames,
        supplemental_aliases=aliases,reference_zero_records=zero,positive_delta_records=positive,
        strict_losses=strict,material_records=material,clipping_count_entries=clips,
        strict_loss_cases=strict_cases,material_cases=material_cases,clip_cases=clip_cases,
        no_saved_candidate_audio=no_audio,all_frozen_source_data_pins_unchanged=True)
    dump(R/'AUDIT.json',audit)
    eligible=validation['development_eligible'] and measured['basic_engineering']['passed'] and bool(measured['conditional_engineering'] and measured['conditional_engineering']['passed'])
    tf=1.-train['selected_objective']/train['baseline_objective']
    fractions={k:1.-tm['candidate'][k]/tm['baseline'][k] for k in ['absolute_rms','relative_rms','peak_error']}
    result=dict(complete=True,worker='W027',experiment_count=1,
        verdict='DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_NATIVE_REVIEW' if eligible else 'REJECT_BELL_TEMPERATURE_CALIBRATION',
        scientific_failure=not validation['development_eligible'],setup_failure=False,
        partial_coverage=not validation['full248_evaluated'],development_eligible=eligible,true_acceptance=False,
        baseline_commit=plan['baseline_commit'],model='One global Bell softmax normalization temperature; all3existingliterals changed together; other source exact.',
        calibration=dict(evaluations=16,selected_trial=train['selected_trial'],selected_temperature=train['selected_temperature'],
            represented_binary32_temperature=train['represented_binary32_temperature'],
            training_cases=[c['name'] for c in plan['training_cases']],objective='Equal-case mean full relativeMSE',
            baseline=train['baseline_objective'],candidate=train['selected_objective'],fraction_improved=tf,
            weak_identifiability=train['weak_identifiability'],global_optimum_proven=False),
        prospective_target=dict(cases=plan['reserved_target_cases'],means=tm,fractions_improved=fractions,passed=validation['primary_target_pass']),
        validation=dict(coverage=validation['coverage'],records=records,stereo_frames=frames,
            strict_losses=strict,material_records=material,clipping_count_entries=clips,
            clipping_count_cases=len(clip_cases),panel_means=pm,panel_regression_gates_pass=validation['panel_regression_gates_pass'],
            full248_evaluated=validation['full248_evaluated'],authoritative=str(R/'reserved-validation/RESULT.json')),
        basic_engineering_pass=measured['basic_engineering']['passed'],conditional_engineering=measured['conditional_engineering'],
        same_worker_scalar_audit_pass=True,candidate_audio_arrays_saved=0,new_reference_queries=0,
        production_edits=0,native_wrapper_edits=0,git_actions=0,device_actions=0,
        caveats=['Seen cached development data; no prospective fresh acceptance.',
            'One worker and one scalar calibration with16evaluations.',
            'Same-worker source/scalar reconstruction is not independent-person review.',
            'No actual387/native/ARM/state/UI/hardwareCPU/listening/audibleidentity validation.',
            'No baseline/current source promotion. Causal curve effects do not identify vendor internal architecture.',
            'Unscoped CAPI FP matches frozen baseline; actual-native scoped FP review separate.'],
        plan_sha256=sha(R/'PLAN-FREEZE.json'),candidate_freeze_sha256=sha(R/'CANDIDATE-FREEZE.json'))
    dump(R/'RESULT.json',result)
    report=[
        '# W027 — Bell normalization temperature calibration','',
        f'The one-parameter calibration is **{"a development qualifier pending root review" if eligible else "rejected"}**. Selected T={train["selected_temperature"]:.17g} dB (stored float {train["represented_binary32_temperature"]:.17g}), trial{train["selected_trial"]}/16. No production change or true acceptance is claimed.','',
        'The only source delta replaces all three existing Bell normalization temperature literals together. The original Gaussian width, shift, gain and LUT, Priority/Tilt shapes, separate Tilt normalization term, shelf-mode20dB normalization, threshold, detector, synthesis and control path stay byte-identical. At Priority0/Off, combined and Tilt-reference sums are identical and their ratio is exactly1, preserving the Tilt-only curve. This is distinct from prior alternate Bell geometry and precision experiments.','',
        f'The prospective metadata rule finds{len(plan["all_bell_joint_cases"])} Bell joint programs. Training is the required pt-dev-bell-dc-joint-r48000 and the lexicographically first other48k eligible program, accept-end03-mixed-low-high-r48000; selection used input/control metadata only. The objective uses equal-case mean FULL relativeMSE, all original frames/channels, no fitted gain/time/phase/alignment or window selection. Baseline T plus10/40bounds and13golden evaluations total16. Objective {train["baseline_objective"]:.12g} → {train["selected_objective"]:.12g} ({100*tf:.6f}% improvement). This fixed-budget heuristic does not establish a global optimum.','',
        f'The selected candidate was frozen before reserved rendering. Default19 plus all other Bell joint programs, deduped minus training, yields{len(plan["reserved_panel"])} reserved streams;{len(plan["reserved_target_cases"])} Bell joint targets. All{records} original/full/named/alias records across{frames} stereo frames are retained, including q2, original SIDE projections and reference-zero flags. Target ABS/RR fractions improved={100*fractions["absolute_rms"]:.6f}%/{100*fractions["relative_rms"]:.6f}% (>=1%each required); peak fraction={100*fractions["peak_error"]:.6f}%. Target passes={validation["primary_target_pass"]}.','',
        f'Unchanged safeguards find **{strict} strict losses, {material} material records, {len(clip_cases)} cases with increased clipping ({clips} convention entries)**. Panel regression gates pass={validation["panel_regression_gates_pass"]}; full248 evaluated={validation["full248_evaluated"]}. All{positive} positive-delta records remain recorded. Specific failures veto aggregate means. See reserved-validation/RESULT.json for all case/window details.','',
        f'Basic engineering passes={measured["basic_engineering"]["passed"]}: all16trial libraries build (the baseline reuses its exact original binary), selected curve grid{measured["basic_engineering"]["curve_rows"]} rows/{measured["basic_engineering"]["curve_amplitude_values"]} amplitudes finite and positive;{measured["basic_engineering"]["unchanged_curve_rows_bitexact"]} Priority0/Off/shelf rows exact to baseline. Synthetic input/output onset remains31 and API latency0 at44.1/48/96/192k. Only scalar curve normalization changes; filter/detector/state topology and phase rules are unchanged, but redistributed per-band gains can alter composite causal phase. No audioFIFO or copied delay is added.','',
        'Full analytic/block/reset/sanitizer engineering was prospectively conditional on scientific qualification; see CONDITIONAL-ENGINEERING.json if it ran. Scientific rejection does not need those additional compatibility costs. AUDIT.json reconstructs the optimizer positions/objectives/selected source and all saved scalar gates separately, without rerendering or loading references. This is same-worker verification, not an independent reviewer.','',
        'All candidate audio was casewise in memory then discarded. No audio arrays/files, new Waves/reference calls, Git/index/production source edits, device actions, native wrapper or hardware changes occurred. References are seen development; no prospective fresh acceptance,387/ARM/state/UI/listening or audible identity claim is supported.','',
        f'PLAN-FREEZE SHA `{sha(R/"PLAN-FREEZE.json")}`; exact selected candidate/source/library are in CANDIDATE-FREEZE.json. RESULT.json is the scalar handoff; FINAL-PINS.json seals the lane after writers close.','']
    (R/'REPORT.md').write_text('\n'.join(report))
    local={str(p):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name!='FINAL-PINS.json'}
    dump(R/'FINAL-PINS.json',dict(complete=True,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        local_files=local,external_pins=plan['pins'],all_writers_closed_before_seal=True,
        candidate_audio_arrays_saved=0,production_changes=0))


if __name__=='__main__':
    main()
