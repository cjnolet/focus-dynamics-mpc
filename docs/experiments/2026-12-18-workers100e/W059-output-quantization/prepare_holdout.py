"""Prepare only; no vendor/plugin execution. Root alone may acquire this proposal."""
from pathlib import Path
import ast, importlib.util, json, sys, tempfile
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('_w059_holdout', Path(__file__).with_name('experiment.py'))
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)

def main():
    E.verify()
    assert E.read(E.R/'RESULT.json')['decision']['cached_manual_quantization_supported']
    old = E.read(E.W/'W055-autogain-fullwet-equal-target/CAPTURE-PROPOSAL.json')
    proposal = dict(complete=True, worker='W059', root_only=True, worker_reference_calls_authorized=0,
                    new_reference_stream_budget=2, cached_validation_required=True,
                    reference_component=old['reference_component'], reference_bundle=old['reference_bundle'],
                    reviewer_plan_sha256=E.sha(E.R/'PLAN-FREEZE.json'), cases=E.holdout_cases(),
                    generator_source=str(E.R/'experiment.py'), generator_function='generate_holdout',
                    generator_formula='n=original sample index, SIDE=(-1)^n/128; L=SIDE,R=-SIDE, float32, MID identically zero.',
                    processing='Fresh instance per stream; original raw128 calls shortened only at declared250ms control bounds; no priming/reset/delay/alignment/resampling. Exact public normalized readback controls.',
                    prediction='Known source times prescribed gain state, updated before each sample: float32(gain[n]*input[n]); unity reset; existing20ms one-pole and exact existing float amplitude table. No gain inferred from output.',
                    models=dict(primary='manual_output_quantized', diagnostic_only=['continuous_control']),
                    gates='Every full/level_all/level_settled stereo record primaryRR<=1e-4 ANDpeak<=1e-6; finite/fullshape/headroom<.9/actual-readback/component/API0 guards. Failure retains every record and blocks complete holdout support; settled results remain descriptive. No model/gate change or retries after capture.',
                    transient_storage='Root creates one case in owned TemporaryDirectory, captures once, retains root-authorized references/provenance only, then cleans input and prediction before next case.',
                    source_or_device_changes_authorized=False)
    E.dump(E.R/'HOLDOUT-PROPOSAL.json', proposal)
    rows = []
    known = E.read(E.W/'oracle07-autogain-routing/validation/capture-plan.json')
    for c in proposal['cases']:
        x = E.generate_holdout(c)
        assert E.np.array_equal(x[:, 0].astype(float)+x[:, 1], E.np.zeros(len(x)))
        assert all(E.G.inverse(E.G.normalized(p), p) == a for p, a in zip(c['controls'], c['actual_exposed_core_controls']))
        with tempfile.TemporaryDirectory(prefix='holdout-preflight-', dir=E.R) as temporary:
            t = Path(temporary)
            E.np.save(t/'input.npy', x)
            x.tofile(t/'input.f32')
            payload = proposal | dict(cases=[c | dict(input=str(t/'input.npy'), input_f32=str(t/'input.f32'))])
            schema = E.G.validate(payload, known)
            assert schema['all_cases_valid']
            q = []
            for i, p in enumerate(c['actual_exposed_core_controls']):
                q.append(dict(segment=i, nominal_output=c['controls'][i]['output'], actual_output=p['output'],
                              quantized_output=float(E.qdb(p['output'])),
                              primary_source_gain=E.target(p, 'manual_output_quantized'),
                              continuous_source_gain=E.target(p, 'continuous_control'),
                              actual_exact_tie=i in c['actual_tie_indices']))
            rows.append(dict(name=c['name'], schema=schema, input_raw_sha256=E.hashlib.sha256(x.tobytes()).hexdigest(),
                             original_frames=c['frames'], pure_side_exact=True, controls=q))
        assert not t.exists()
        del x
    E.dump(E.R/'HOLDOUT-PREFLIGHT.json', dict(complete=True, all_pass=True, cases=rows,
                                           reference_calls=0, retained_generated_audio=0))
    pins = {str(p): E.sha(p) for p in [Path(__file__).resolve(), E.R/'experiment.py', E.R/'probe.cpp',
              E.R/'PLAN-FREEZE.json', E.R/'RESULT.json', E.R/'ENGINEERING.json', E.R/'HOLDOUT-PROPOSAL.json',
              E.R/'HOLDOUT-PREFLIGHT.json']}
    E.dump(E.R/'ROOT-READY-REQUEST.json', dict(complete=True, worker='W059', root_only=True,
             action='Acquire two predeclared neutral Output automation streams with verified serialized oracle; worker has made no reference calls.',
             acquisition_budget=2, cached_validation_budget=1, no_retry=True,
             proposal=str(E.R/'HOLDOUT-PROPOSAL.json'), generator=str(E.R/'experiment.py')+'::generate_holdout',
             no_gain_fit=True, cached_identification_only_until_root_acceptance=True,
             startup_caveat='Full-prefix startup residuals remain in W055 and W038. High positive Output cold/transition behavior may fail the strict peak guard independently of settled quantization; all windows and original prospective gates remain, with no postcapture relaxation.',
             pins=pins))
    print('ROOT_READY', len(proposal['cases']), flush=True)

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
