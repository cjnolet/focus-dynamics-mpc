"""ROOT ONLY. One cached uint32 validation then two once-only casewise streams."""
from pathlib import Path
import argparse, ast, importlib.util, shutil, subprocess, sys, tempfile, traceback
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('_w062_protocol', Path(__file__).with_name('protocol.py'))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
np = P.np

def launch(argv, folder):
    with (folder/'stdout').open('x') as o, (folder/'stderr').open('x') as e:
        r = subprocess.run(argv, stdout=o, stderr=e, timeout=120)
    P.dump(folder/'EXIT.json', dict(returncode=r.returncode))
    assert r.returncode == 0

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
    assert serialized is True
    P.verify()
    ready = P.read(P.R/'ROOT-READY-REQUEST.json')
    for p, h in ready['pins'].items(): assert P.sha(p) == h, p
    old = P.read(P.W/'oracle07-autogain-routing/ROOT-ORACLE-FREEZE.json')
    expected = P.read(P.OLD/'HOLDOUT-PROPOSAL.json')
    cs = P.cases()
    destination = Path(destination).resolve()
    assert not destination.exists(), 'Once-only directory; no retry/overwrite.'
    assert shutil.disk_usage(destination.parent).free >= 4*1024**3
    destination.mkdir()
    (destination/'validation').mkdir()
    (destination/'reference').mkdir()
    P.dump(destination/'ROOT-ORACLE-FREEZE.json', dict(complete=True, worker='W062',
        root_serialized=True, once_only=True, new_reference_budget=2, validation_budget=1,
        component=old['component'], host=old['host'], case_order=[c['name'] for c in cs],
        source_plan_sha256=P.sha(P.R/'PLAN-FREEZE.json'), readiness_sha256=P.sha(P.R/'ROOT-READY-REQUEST.json'),
        pins=ready['pins']))
    vplan = P.read(P.W/'oracle07-autogain-routing/validation/capture-plan.json')
    P.dump(destination/'validation/capture-plan.json', vplan)
    launch([old['host'], str(destination/'validation/capture-plan.json')], destination/'validation')
    vh = P.read(destination/'validation/HOST-REPORT.json')
    assert vh['complete'] and vh['component'] == old['component'] and len(vh['cases']) == 1
    assert (destination/'validation'/vh['cases'][0]['output']).read_bytes() == Path(old['validation_original_reference_f32']).read_bytes()
    assert vh['cases'][0]['reported_latency_samples'] == 0
    P.dump(destination/'VALIDATION-PASS.json', dict(complete=True, fulluint32exact=True, API0=True))
    manifest = []
    for c in cs:
        with tempfile.TemporaryDirectory(prefix=c['name']+'-', dir=destination) as temporary:
            tmp = Path(temporary)
            x = P.generate(c)
            np.save(tmp/'input.npy', x)
            x.tofile(tmp/'input.f32')
            case = c | dict(input=str(tmp/'input.npy'), input_f32=str(tmp/'input.f32'),
                input_sha256=P.sha(tmp/'input.npy'), input_f32_sha256=P.sha(tmp/'input.f32'))
            payload = dict(reference_component=old['component'], reference_bundle=expected['reference_bundle'],
                reviewer_plan_sha256=P.sha(P.R/'PLAN-FREEZE.json'), cases=[case])
            assert P.G.validate(payload, vplan)['all_cases_valid']
            P.dump(tmp/'capture-plan.json', payload)
            launch([old['host'], str(tmp/'capture-plan.json')], tmp)
            h = P.read(tmp/'HOST-REPORT.json')
            assert h['complete'] and h['component'] == old['component'] and len(h['cases']) == 1
            actual = check_host_case(c, h['cases'][0])
            output = tmp/h['cases'][0]['output']
            y = np.fromfile(output, np.float32).reshape(-1, 2)
            assert y.shape == x.shape and np.isfinite(y).all()
            target = destination/'reference'/output.name
            assert not target.exists()
            output.rename(target)
            P.dump(destination/'reference'/(c['name']+'-HOST-REPORT.json'), h)
            P.dump(destination/'reference'/(c['name']+'-CAPTURE-PLAN.json'), payload)
            manifest.append(dict(name=c['name'], reference_raw=str(target), reference_raw_sha256=P.sha(target),
                input_raw_sha256=case['input_f32_sha256'], frames=len(y), peak=float(np.max(np.abs(y))),
                actual_process_controls=actual))
            print('CAPTURED', c['name'], flush=True)
            del x, y
    P.verify()
    P.dump(destination/'ACQUISITION-RESULT.json', dict(complete=True, root_serialized_capture=True,
        cached_validation_uint32_exact=True, component_pins_verified=True, all_control_readbacks_exact=True,
        all_API_latencies_zero=True, once_only_no_retry=True, new_reference_streams=2, cached_validation_streams=1,
        cases=manifest, casewise_transient_inputs_cleaned=True, candidate_audio_saved=0, source_or_device_changes=0))
    P.analyze(destination/'ACQUISITION-RESULT.json', destination/'REFERENCE-RESULT.json')

if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--destination', type=Path, required=True)
    p.add_argument('--root-serialized', action='store_true', required=True)
    a = p.parse_args()
    try: acquire(a.destination, a.root_serialized)
    except BaseException as e:
        if a.destination.exists() and not (a.destination/'ERROR.json').exists():
            P.dump(a.destination/'ERROR.json', dict(error=repr(e), traceback=traceback.format_exc()))
        raise
