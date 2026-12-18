from pathlib import Path
import sys
sys.dont_write_bytecode = True
import ast, datetime, hashlib, json

R = Path(__file__).resolve().parent
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(p, x):
    with Path(p).open('x') as f:
        f.write(json.dumps(x, indent=2, allow_nan=False)+'\n')


def main():
    plan = read(R / 'PLAN-FREEZE.json')
    training = read(R / 'TRAINING-RESULT.json')
    measured = read(R / 'MEASURED-RESULT.json')
    audit = read(R / 'AUDIT.json')
    validation = read(R / 'reserved-validation/RESULT.json')
    panel = read(R / 'reserved-validation/PANEL.json')
    engineering = read(R / 'ENGINEERING-RESULT.json')
    assert audit['passed'] and measured['complete'] and engineering['all_pass']
    assert validation['verdict'] == 'REJECT_PROSPECTIVE_TEST'
    assert not validation['development_eligible'] and not validation['full248_evaluated']
    training_improvement = 1.-training['selected_objective']/training['baseline_objective']
    target = panel['target_means']
    target_improvements = {k:1.-target['candidate'][k]/target['baseline'][k]
                           for k in ['absolute_rms','relative_rms','peak_error']}
    result = dict(complete=True, worker='W015', experiment_count=1,
        verdict='REJECT_GLOBAL_ATTACK_SCALE_CALIBRATION', scientific_failure=True,
        setup_failure=False, partial_coverage=True, development_eligible=False,
        true_acceptance=False, baseline_commit=plan['baseline_commit'],
        model='One global preparation attack tau multiplier; original single absolute-amplitude tracker, table interpolation and release unchanged.',
        calibration=dict(trials=16, selected_trial=training['selected_trial'],
            selected_alpha=training['selected_alpha'], baseline_mse=training['baseline_objective'],
            selected_mse=training['selected_objective'], mse_improvement_fraction=training_improvement,
            train_streams=2, train_original_stereo_frames=201600,
            weak_identifiability=training['weak_identifiability'],
            no_heldout_output_used_for_selection=True, global_optimum_claim=False),
        coverage=validation['coverage'] | dict(total_records=audit['reserved_records'],
            full248_evaluated=False, remaining_248_not_evaluated=248-validation['coverage']['full'],
            panel_overlap=plan['panel_overlap']),
        reserved_target=dict(cases=plan['reserved_target_cases'], gate_pass=validation['primary_target_pass'],
            means=target, improvement_fractions=target_improvements,
            target_minimum_abs_and_rr_improvement_fraction=.01),
        panel=dict(regression_gates_pass=False, means=panel['panel_means'],
            strict_losses=len(validation['strict_losses']),
            material_records=len(validation['material_regressions']),
            material_original_records=len(validation['material_regressions'])-audit['material_supplemental_aliases'],
            material_supplemental_aliases=audit['material_supplemental_aliases'],
            clipping_count_cases=audit['clipping_count_cases'], clipping_count_convention_entries=len(validation['clipping_count_increases']),
            positive_delta_records=audit['positive_delta_records'], nonfinite_cases=0,
            failures_retained=str(R / 'reserved-validation/RESULT.json')),
        strict_losses=validation['strict_losses'], clipping_count_increases=validation['clipping_count_increases'],
        engineering=dict(all_pass=True, normal_and_asan_ubsan=True,
            contract=engineering['runs'][0]['detail'], decimal=engineering['decimal'],
            original_live_tests='live_dynamics/live_controls_observed/live_stability all pass normal and ASan+UBSan.',
            alpha1_original_source_and_library_exact=True,
            release_source_exact=True, interpolation_source_exact=True),
        independent_audit=dict(passed=True, scope=audit['audit_scope'],
            records=audit['reserved_records'], maximum_mean_reduction_difference=audit['maximum_mean_reduction_difference']),
        boundaries=dict(no_new_reference_calls=True, oracle_data_seen_mechanism=True,
            no_fresh_acceptance=True, no_audible_identity_or_listening_claim=True,
            actual_native387_arm_state_ui_not_tested=True,
            production_source_edits=0, native_wrapper_edits=0, git_actions=0, device_actions=0,
            saved_candidate_audio_arrays=0, no_after_rejection_candidate=True),
        files={name:dict(path=str(R / name), sha256=sha(R / name)) for name in [
            'PLAN-FREEZE.json','NOVELTY-INVENTORY.json','TRAINING-RESULT.json','CANDIDATE-FREEZE.json',
            'candidate.patch','ENGINEERING-RESULT.json','AUDIT.json','reserved-validation/RESULT.json']})
    dump(R / 'RESULT.json', result)
    report = f'''# W015 — one global attack-time calibration

The registered single-parameter model is **rejected**. A globally slower attack improves the two training tones and all three designated Hard/fast rate analogues, but fails the unchanged protection gates. There is no full248 extension, source promotion or accepted sonic correction.

The selected attack-time multiplier is **{training['selected_alpha']:.17g}** (trial{training['selected_trial']} of16). At each integer table knot the candidate uses `float(1-exp(-1/(sr*(k+1)*.001*timeFactor[b]*alpha)))`. Only that preparation expression changes. Current float table interpolation in Speed and the entire release expression/interpolation remain exact. The same alpha applies to every band, rate, Knee, control and signal. There is no added state, processing allocation, queue or audio FIFO. Alpha1 retains the original expression and exact immutable baseline library, and reproduces both original oracle02 full/named scalar scores exactly.

The plan froze alpha∈[0.5,4], two original48k MID-only Threshold−42 / Speed1,25 streams, full-waveform mean squared error and a fixed16-evaluation optimizer before candidate audio. Evaluation order was baseline1, both endpoints, then13 golden-section evaluations (two initial interiors plus11 updates). The minimum observed objective selected trial13; golden section does not prove a global optimum. Every source/library and scalar trial is retained. The selected exact library/header and engineering binaries were frozen before reserved rendering; no after-failure alternative was tried.

| Full-stereo training MSE | Baseline | Selected |
| --- | ---: | ---: |
| Threshold−42 Speed1 | 3.182113266789402e−6 | 2.7117036918329364e−6 |
| Threshold−42 Speed25 | 1.6792929625189992e−6 | 5.32767451881286e−7 |
| Two-stream mean | {training['baseline_objective']:.12g} | {training['selected_objective']:.12g} |

Training meanMSE falls {100*training_improvement:.6f}%. Both100800-frame original streams retain every frame/channel, prefix and tail. Actual exposed Speed25 and Output controls are preserved from the root oracle freeze. There is no per-case gain, phase, timing, alignment, resampling, trimming or h0-only fit.

The fixed reserved set is the current default19 union the three W003 Hard/fast rate analogues. The48k analogue already occurs in default19, so this is **21 unique streams**, not22. It completes21 full records,827 original named records and2 supplemental physical-prefix aliases:850 total records. All original bounds, stereo/MID/normalized-SIDE projections, reference-zero flags and both clipping conventions remain. Sixteen records have zero reference energy; their flags are retained. The cases and these oracle measurements are seen development/mechanism data, not fresh reference acceptance.

| Three Hard/fast analogue means | Baseline | Candidate |
| --- | ---: | ---: |
| Absolute RMS error | {target['baseline']['absolute_rms']:.12g} | {target['candidate']['absolute_rms']:.12g} |
| Relative RMS error | {target['baseline']['relative_rms']:.12g} | {target['candidate']['relative_rms']:.12g} |
| Peak error | {target['baseline']['peak_error']:.12g} | {target['candidate']['peak_error']:.12g} |

Their ABS/RR improvements are {100*target_improvements['absolute_rms']:.6f}% / {100*target_improvements['relative_rms']:.6f}%, meeting the prospective1% target with nonincreasing mean peak. They are three rate analogues of one multitone program, not independent music programs. This benefit does not override the protected failures: **1 strict loss,486 material records (485 original plus1 supplemental alias), and4 cases with increased unexpected-clipping counts** (8 entries across two conventions). All620 records with any positive ABS/RR/peak delta remain in the saved scalar results. No nonfinite output occurs.

The strict loss is Hard Manual48k, `step2-first3samples` normalized-SIDE [120000,120003): RR3.05443837704e−5→0.00440257226277 and peak1.07288360596e−6→0.000100135803223. It fails the original conjunctive RR/peak1e−4 gate. Unexpected clipped channel-sample counts rise3622→6822 in Hard88.2k,1273→3364 in strong-limiting case08,4292→6525 in knee09, and2978→7213 in Soft192k; both0.989999 and0.99 conventions agree in each case. Panel meanABS falls slightly ({panel['panel_means']['baseline']['absolute_rms']:.12g}→{panel['panel_means']['candidate']['absolute_rms']:.12g}), but meanRR worsens ({panel['panel_means']['baseline']['relative_rms']:.12g}→{panel['panel_means']['candidate']['relative_rms']:.12g}). Aggregate improvements never waive a strict/material/clipping failure. The remaining227 streams and all nested193/195/199/224/248 means are unevaluated.

Normal and ASan+UBSan engineering both pass:76800 exact candidate-attack/original-release table checks,76800 positivity/bounds/monotonicity checks,3932160 closed-form recurrence step samples (maximum error3.5527136788e−15),18 block-partition comparisons,6 reset comparisons,6 exact Threshold0 neutrality cases and6 neutral input-onset/API0 cases. The original Live dynamics, controls and stability tests pass in both builds. An independent80-digit Decimal formula checks1344 sparse coefficient values with zero failures; maximum absolute error1.25349174955e−9 and maximum floatULP error0.499466403978. This validates the defined arithmetic/model, not IDX's internal implementation or its sonic acceptance. Causal envelope dynamics are separate from signal onset; no added audio latency is inferred.

Novelty review inventories409 prior source headers and relevant rejected reports. Prior integer/public Speed quantization changes coefficient-table selection; analytic fractional Speed removes current interpolation; coefficient smoothing adds a separate20ms state; RMS arms square the detector and take a root; the two-stage absolute cascade adds an envelope stage with half tau; independent dual envelopes use their maximum. W015 keeps the existing one-stage rectified detector, unchanged release and unchanged interpolation, and calibrates only one global attack tau. No exact prior candidate was found. The new measured envelope evidence motivates testing that scale, but the failure shows this one-parameter model cannot be promoted; it does not establish a universal vendor time constant or uniquely locate the remaining mismatch.

An independent same-worker audit verifies all16 optimizer positions, minimum selection, training MSE reductions, exact selected source/library,112 unchanged other-header comparisons, all850 saved-record gate decisions, clipping decisions, original reference flags and panel/target means. Independent `math.fsum` mean reduction differs by at most2.77555756156e−17. This is an independent saved-scalar/source audit, not a second waveform capture or rerender. All initial source/data/helper pins remain unchanged. The trial0 baseline library is byte-identical to current main.

No Waves/reference load, Git/index operation, production/native-wrapper edit, device action, deployment or global-plugin change occurred. No candidate audio, sample vectors or per-case arrays were saved; each in-memory output was discarded after scalar scoring. Actual387 native/ARM/state/UI compatibility, hardware CPU, listening and fresh acceptance were not tested. The source patch is a private rejected experiment only. PLAN-FREEZE.json SHA `{sha(R / 'PLAN-FREEZE.json')}` precedes outputs; CANDIDATE-FREEZE.json pins the selected model before reserved tests. RESULT.json is the strict scalar handoff, reserved-validation/RESULT.json retains every veto, and FINAL-PINS.json seals the lane after writers close.
'''
    with (R / 'REPORT.md').open('x') as f:
        f.write(report)
    external = dict(plan['pins'])
    baseline = read(R.parent / 'BASELINE.json')
    for c in baseline['cases']:
        if c['name'] in plan['reserved_panel']:
            for k in ['input','reference','baseline_output']:
                external[c[k]] = c[k+'_sha256']
    for p, h in external.items():
        assert sha(p) == h, p
    # Reject nonstandard JSON constants in every lane JSON before closing evidence.
    def invalid_constant(value):
        raise ValueError(value)
    for p in R.rglob('*.json'):
        json.loads(p.read_text(), parse_constant=invalid_constant)
    own = {str(p):sha(p) for p in sorted(R.rglob('*')) if p.is_file() and p.name != 'FINAL-PINS.json'}
    dump(R / 'FINAL-PINS.json', dict(complete=True,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        worker='W015', all_writers_closed_before_seal=True,
        own_files=own, external_pins=external, new_candidate_audio_files=0,
        verdict='REJECT_GLOBAL_ATTACK_SCALE_CALIBRATION'))


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
