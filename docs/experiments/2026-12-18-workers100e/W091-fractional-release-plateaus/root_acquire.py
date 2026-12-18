"""ROOT ONLY: cached validation, then sixteen once-only casewise reference streams.

This source is supplied by W091 but the worker must never execute it. Root must
independently authorize/freeze its host and destination before calling main().
"""
from pathlib import Path
import argparse, ast, importlib.util, json, shutil, subprocess, sys, tempfile, traceback
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('_w091_protocol', Path(__file__).with_name('protocol.py'))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
np = P.np

def launch(argv, folder):
    with (folder/'stdout').open('x') as o, (folder/'stderr').open('x') as e:
        result = subprocess.run(argv, stdout=o, stderr=e, timeout=120)
    P.dump(folder/'EXIT.json', dict(returncode=result.returncode))
    assert result.returncode == 0

def check_host_case(c, h):
    assert h['name'] == c['name'] and h['reported_latency_samples'] == 0
    assert h['frames'] == c['frames'] and h['rate'] == c['rate']
    assert len(h['events']) == len(c['controls'])
    actual = []
    for i, event in enumerate(h['events']):
        assert event['frame'] == c['bounds'][i]
        assert event['reported_latency_before_segment'] == event['reported_latency_after_segment'] == 0
        n = {}
        for key, expected in c['expected_normalized_readbacks'][i].items():
            row = event['readbacks'][key]
            assert np.float32(row['normalized_requested']) == np.float32(expected)
            assert np.float32(row['normalized_readback']) == np.float32(expected)
            n[key] = float(np.float32(row['normalized_readback']))
        p = P.G.inverse(n, c['controls'][i])
        assert p == c['actual_exposed_core_controls'][i]
        actual.append(p)
    return actual

def acquire(destination, serialized):
    assert serialized is True, 'Root-only serialized execution must be explicit.'
    P.verify()
    ready = P.read(P.R/'ROOT-READY-REQUEST.json')
    for path, digest in ready['pins'].items(): assert P.sha(path) == digest, path
    cs = P.cases()
    old = P.read(P.W/'oracle07-autogain-routing/ROOT-ORACLE-FREEZE.json')
    destination = Path(destination).resolve()
    assert not destination.exists(), 'New once-only directory required; no overwrite or silent retry.'
    assert shutil.disk_usage(destination.parent).free >= 4*1024**3
    destination.mkdir()
    (destination/'reference').mkdir()
    (destination/'validation').mkdir()
    expected = P.read(P.R/'CAPTURE-PROPOSAL.json')
    assert expected['cases'] == cs
    pins = {str(p): P.sha(p) for p in [P.R/'PLAN-FREEZE.json', P.R/'CAPTURE-PROPOSAL.json',
            P.R/'protocol.py', Path(__file__).resolve(), Path(old['host']),
            P.W/'oracle07-autogain-routing/validation/capture-plan.json', Path(old['validation_original_reference_f32'])]}
    P.dump(destination/'ROOT-ORACLE-FREEZE.json', dict(complete=True, worker='W091', new_reference_budget=16,
        validation_budget=1, component=old['component'], host=old['host'], source_plan_sha256=P.sha(P.R/'PLAN-FREEZE.json'),
        root_serialized=True, once_only=True, casewise_transient_inputs=True, case_order=[c['name'] for c in cs], pins=pins))
    vplan = P.read(P.W/'oracle07-autogain-routing/validation/capture-plan.json')
    P.dump(destination/'validation/capture-plan.json', vplan)
    launch([old['host'], str(destination/'validation/capture-plan.json')], destination/'validation')
    vh = P.read(destination/'validation/HOST-REPORT.json')
    assert vh['complete'] and vh['component'] == old['component'] and len(vh['cases']) == 1
    vraw = destination/'validation'/vh['cases'][0]['output']
    assert vraw.read_bytes() == Path(old['validation_original_reference_f32']).read_bytes()
    assert vh['cases'][0]['reported_latency_samples'] == 0
    P.dump(destination/'VALIDATION-PASS.json', dict(complete=True, fulluint32exact=True, API0=True))
    manifest = []
    for c in cs:
        # No full input corpus is materialized. Every input and generated prediction
        # is discarded before the next program. Only authorized raw reference remains.
        with tempfile.TemporaryDirectory(prefix=c['name']+'-', dir=destination) as temporary:
            tmp = Path(temporary)
            x = P.generate(c)
            p, raw = tmp/'input.npy', tmp/'input.f32'
            np.save(p, x)
            x.tofile(raw)
            case = c | dict(input=str(p), input_f32=str(raw), input_sha256=P.sha(p), input_f32_sha256=P.sha(raw))
            payload = dict(reference_component=old['component'], reference_bundle=expected['reference_bundle'],
                           reviewer_plan_sha256=P.sha(P.R/'PLAN-FREEZE.json'), cases=[case])
            schema = P.G.validate(payload, vplan)
            assert schema['all_cases_valid'] and schema['cases'] == 1
            P.dump(tmp/'capture-plan.json', payload)
            launch([old['host'], str(tmp/'capture-plan.json')], tmp)
            h = P.read(tmp/'HOST-REPORT.json')
            assert h['complete'] and h['component'] == old['component'] and len(h['cases']) == 1
            actual = check_host_case(c, h['cases'][0])
            P.A.check_case(c, h)
            output = tmp/h['cases'][0]['output']
            y = np.fromfile(output, np.float32).reshape(-1, 2)
            assert y.shape == x.shape and np.isfinite(y).all()
            target = destination/'reference'/output.name
            assert not target.exists()
            output.rename(target)
            P.dump(destination/'reference'/(c['name']+'-HOST-REPORT.json'), h)
            P.dump(destination/'reference'/(c['name']+'-CAPTURE-PLAN.json'), payload)
            manifest.append(dict(name=c['name'], reference_raw=str(target), reference_raw_sha256=P.sha(target),
                                 capture_plan=str(destination/'reference'/(c['name']+'-CAPTURE-PLAN.json')),
                                 host_report=str(destination/'reference'/(c['name']+'-HOST-REPORT.json')),
                                 input_raw_sha256=case['input_f32_sha256'], frames=len(y),
                                 peak=float(np.max(np.abs(y))), actual_process_controls=actual))
            print('CAPTURED', c['name'], 'peak', manifest[-1]['peak'], flush=True)
            del x, y
    for path, digest in pins.items():
        assert P.sha(path) == digest, path
    P.verify()
    attestation = dict(complete=True, root_serialized_capture=True, cached_validation_uint32_exact=True,
        component_pins_verified=True, all_control_readbacks_exact=True, all_API_latencies_zero=True,
        once_only_no_retry=True, new_reference_streams=16, cached_validation_streams=1, cases=manifest,
        casewise_transient_inputs_cleaned=True, candidate_audio_saved=0, source_or_device_changes=0)
    P.dump(destination/'ACQUISITION-RESULT.json', attestation)
    P.analyze(destination/'ACQUISITION-RESULT.json', destination/'REFERENCE-RESULT.json')

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--destination', type=Path, required=True)
    p.add_argument('--root-serialized', action='store_true', required=True)
    a = p.parse_args()
    try:
        acquire(a.destination, a.root_serialized)
    except BaseException as e:
        if a.destination.exists() and not (a.destination/'ERROR.json').exists():
            P.dump(a.destination/'ERROR.json', dict(error=repr(e), traceback=traceback.format_exc()))
        raise
