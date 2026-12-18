"""Additive control-schema setup correction. No vendor/plugin execution."""
from pathlib import Path
import ast, importlib.util, sys, tempfile
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('_w059_holdout_v2', Path(__file__).with_name('experiment.py'))
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)

def cases():
    # Original21 levels retained in order; appended exact public negative/positive
    # ties. This resolves only a pre-acquisition metadata assertion, not audio.
    levels = [-29.97, 23.97, -.25, .25, -1.25, 1.25, -8.25, 8.25,
              -6.0999, 6.0999, -6.1001, 6.1001, -6.1, 6.1,
              -.0499, .0499, -.0501, .0501, -.0001, .0001, 0., -3.75, .75]
    out = []
    for rate in (48000, 96000):
        length = rate//4
        controls = [dict(bypass=False, threshold=0., auto_gain='Manual ', output=v,
                         speed=23., knee='Hard ', priority=0., tilt=0., mix=100.,
                         priority_freq=1000., priority_type='Bell ', priority_on_off='Off ')
                    for v in levels]
        normalized = [E.G.normalized(p) for p in controls]
        actual = [E.G.inverse(n, p) for n, p in zip(normalized, controls)]
        windows = {'full': [0, len(levels)*length]}
        for i in range(len(levels)):
            windows[f'level_{i:02d}_all'] = [i*length, (i+1)*length]
            windows[f'level_{i:02d}_settled'] = [i*length+rate//5, (i+1)*length]
        ties = [i for i, p in enumerate(actual) if abs(p['output'])*10.%1. == .5]
        assert any(actual[i]['output'] < 0 for i in ties) and any(actual[i]['output'] > 0 for i in ties)
        out.append(dict(name=f'w059-neutral-output-r{rate:06d}', rate=rate, frames=len(levels)*length,
                        controls=controls, bounds=[i*length for i in range(len(levels)+1)], windows=windows,
                        expected_normalized_readbacks=normalized, actual_exposed_core_controls=actual,
                        input_generator='W059 experiment.generate_holdout(case)', nominal_outputs=levels,
                        actual_tie_indices=ties))
    return out

def main():
    E.verify()
    assert E.read(E.R/'RESULT.json')['decision']['cached_manual_quantization_supported']
    E.dump(E.R/'HOLDOUT-SETUP-CORRECTION.json', dict(complete=True, scientific_model_changed=False,
        original_failed_source=str(E.R/'prepare_holdout.py'), original_source_sha256=E.sha(E.R/'prepare_holdout.py'),
        failure='AssertionError in frozen holdout_cases: negative nominal .25/-1.25/-8.25 levels are not exact ties after float32 public inverse.',
        outputs_before_failure=0, reference_calls_before_failure=0, primary_cached_results_unchanged=True,
        correction='Retain all21 levels and append -3.75,+0.75 exact public inverse ties; same equation, rates,250ms segments, all original gates. Prospective source setup correction before any new capture.'))
    old = E.read(E.W/'W055-autogain-fullwet-equal-target/CAPTURE-PROPOSAL.json')
    proposal = dict(complete=True, worker='W059', root_only=True, worker_reference_calls_authorized=0,
        new_reference_stream_budget=2, cached_validation_required=True,
        reference_component=old['reference_component'], reference_bundle=old['reference_bundle'],
        reviewer_plan_sha256=E.sha(E.R/'PLAN-FREEZE.json'), cases=cases(),
        generator_source=str(E.R/'experiment.py'), generator_function='generate_holdout',
        generator_formula='n=original sample index;SIDE=(-1)^n/128;L=SIDE,R=-SIDE,float32,MID identically zero.',
        processing='Fresh instance per stream; raw128 calls shortened only at declared250ms control bounds; no extra reset/priming/delay/alignment/resampling. Exact public normalized readbacks.',
        prediction='float32(gain[n]*input[n]); unity reset; existing20ms one-pole before eachsample and exact existing float amplitude table. No output-derived gain.',
        primary='manual_output_quantized', diagnostic_only=['continuous_control'],
        gates='Every full/level_all/level_settled stereo record primaryRR<=1e-4 ANDpeak<=1e-6, finite/fullshape/headroom<.9/exact-readback/component/API0. Failure retains every record and blocks complete holdout support; settled results remain descriptive. No postcapture model/gate change/retry.',
        transient_storage='Root materializes/scorers/cleans one case in owned TemporaryDirectory before next. Retain root-authorized references/provenance only.',
        source_or_device_changes_authorized=False)
    E.dump(E.R/'HOLDOUT-PROPOSAL.json', proposal)
    known = E.read(E.W/'oracle07-autogain-routing/validation/capture-plan.json')
    rows = []
    for c in proposal['cases']:
        x = E.generate_holdout(c)
        assert E.np.array_equal(x[:, 0].astype(float)+x[:, 1], E.np.zeros(len(x)))
        with tempfile.TemporaryDirectory(prefix='holdout-preflight-', dir=E.R) as temporary:
            t = Path(temporary)
            E.np.save(t/'input.npy', x)
            x.tofile(t/'input.f32')
            payload = proposal | dict(cases=[c | dict(input=str(t/'input.npy'), input_f32=str(t/'input.f32'))])
            schema = E.G.validate(payload, known)
            assert schema['all_cases_valid']
            rows.append(dict(name=c['name'], schema=schema, input_raw_sha256=E.hashlib.sha256(x.tobytes()).hexdigest(),
                pure_side_exact=True, controls=[dict(segment=i, nominal_output=c['controls'][i]['output'],
                actual_output=p['output'], quantized_output=float(E.qdb(p['output'])),
                primary_source_gain=E.target(p, 'manual_output_quantized'), continuous_source_gain=E.target(p, 'continuous_control'),
                actual_exact_tie=i in c['actual_tie_indices']) for i, p in enumerate(c['actual_exposed_core_controls'])]))
        assert not t.exists()
        del x
    E.dump(E.R/'HOLDOUT-PREFLIGHT.json', dict(complete=True, all_pass=True, cases=rows, reference_calls=0, retained_generated_audio=0))
    pins = {str(p): E.sha(p) for p in [Path(__file__).resolve(), E.R/'prepare_holdout.py', E.R/'experiment.py',
        E.R/'probe.cpp', E.R/'PLAN-FREEZE.json', E.R/'RESULT.json', E.R/'ENGINEERING.json',
        E.R/'HOLDOUT-SETUP-CORRECTION.json', E.R/'HOLDOUT-PROPOSAL.json', E.R/'HOLDOUT-PREFLIGHT.json']}
    E.dump(E.R/'ROOT-READY-REQUEST.json', dict(complete=True, worker='W059', root_only=True,
        action='Root may acquire2 once-only predeclared neutral Output automation streams using verified serialized oracle; worker loads0.',
        acquisition_budget=2, cached_validation_budget=1, no_retry=True, proposal=str(E.R/'HOLDOUT-PROPOSAL.json'),
        generator=str(E.R/'experiment.py')+'::generate_holdout', no_gain_fit=True, pins=pins,
        startup_caveat='Residual startup differences remain in cached studies. High positive Output may fail strict full peakguard independently of settled quantization. Retain every original window/gate; no relaxation.',
        cached_identification_is_not_production_acceptance=True))
    print('ROOT_READY', len(proposal['cases']), flush=True)

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
