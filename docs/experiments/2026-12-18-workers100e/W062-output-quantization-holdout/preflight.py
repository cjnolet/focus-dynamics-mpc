"""W062 pre-acquisition schema and independent-public-control audit."""
from pathlib import Path
import ast, importlib.util, tempfile, sys
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location('_w062_preflight', Path(__file__).with_name('protocol.py'))
P = importlib.util.module_from_spec(s)
s.loader.exec_module(P)

def main():
    P.verify()
    known = P.read(P.W/'oracle07-autogain-routing/validation/capture-plan.json')
    proposal = P.read(P.OLD/'HOLDOUT-PROPOSAL.json')
    rows = []
    for c in P.cases():
        x = P.generate(c)
        assert x.shape == (c['frames'], 2) and P.np.array_equal(x[:, 0], -x[:, 1])
        prior = next(z for z in P.read(P.OLD/'HOLDOUT-PREFLIGHT.json')['cases'] if z['name'] == c['name'])
        assert P.hashlib.sha256(x.tobytes()).hexdigest() == prior['input_raw_sha256']
        controls = []
        for i, p in enumerate(c['controls']):
            # Independent Output public encoder/inverse, with one float32
            # normalized boundary and one float32 exposed control boundary.
            v = p['output']
            normalized = float(P.np.float32((v/(60. if v <= 0. else 48.))+.5))
            actual = float(P.np.float32((normalized-.5)*(60. if normalized <= .5 else 48.)))
            assert normalized == c['expected_normalized_readbacks'][i]['output']
            assert actual == c['actual_exposed_core_controls'][i]['output']
            assert float(P.quantize(actual)) == prior['controls'][i]['quantized_output']
            assert P.target(c['actual_exposed_core_controls'][i], 'output_quantized') == prior['controls'][i]['primary_source_gain']
            controls.append(dict(segment=i, nominal_output=v, normalized_output=normalized,
                actual_output=actual, quantized_output=float(P.quantize(actual)),
                exact_public_tie=abs(actual)*10.%1. == .5))
        ties = [r for r in controls if r['exact_public_tie']]
        assert any(r['actual_output'] < 0 for r in ties) and any(r['actual_output'] > 0 for r in ties)
        with tempfile.TemporaryDirectory(prefix='schema-', dir=P.R) as temporary:
            t = Path(temporary)
            P.np.save(t/'input.npy', x)
            x.tofile(t/'input.f32')
            payload = proposal | dict(cases=[c | dict(input=str(t/'input.npy'), input_f32=str(t/'input.f32'))])
            schema = P.G.validate(payload, known)
            assert schema['all_cases_valid']
        assert not t.exists()
        rows.append(dict(name=c['name'], schema=schema, independent_input_and_output_public_inverse=True,
            controls=controls, exact_tie_count=len(ties)))
        del x
    P.dump(P.R/'PREFLIGHT.json', dict(complete=True, all_pass=True, cases=rows,
        reference_calls=0, retained_generated_audio=0))
    pins = {str(p):P.sha(p) for p in [P.R/'PLAN-FREEZE.json', P.R/'protocol.py',
        P.R/'root_acquire.py', Path(__file__).resolve(), P.R/'PREFLIGHT.json']}
    P.dump(P.R/'ROOT-READY-REQUEST.json', dict(complete=True, worker='W062', root_only=True,
        root_fresh_budget=2, root_cached_validation_budget=1, no_retry=True,
        plan=str(P.R/'PLAN-FREEZE.json'), schema_source=str(P.OLD/'HOLDOUT-PROPOSAL.json'),
        driver=str(P.R/'root_acquire.py'),
        command=[str(P.M.parent.parent.parent/'.venv/bin/python'), str(P.R/'root_acquire.py'),
            '--destination', str(P.W/'oracle09-output-quantization-holdout'), '--root-serialized'],
        driver_executes_reducer_after_capture=True, independent_reducer=str(P.R/'protocol.py'),
        primary_guards_unchanged=True, combined_rounding_order_not_identifiable=True,
        production_or_device_changes_authorized=False, pins=pins))
    print('ROOT_READY', P.sha(P.R/'PLAN-FREEZE.json'), flush=True)

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    main()
