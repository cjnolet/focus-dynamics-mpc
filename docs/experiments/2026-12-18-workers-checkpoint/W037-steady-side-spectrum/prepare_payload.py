"""W037 root-only eight-stream procedural acquisition materializer; no plugin loads."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import argparse
import ast
import hashlib
import importlib.util
import json
import tempfile

import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
M = ROOT.parent
SCHEMA = M / 'parallel20d/06-headroom-gain-oracle/common.py'
KNOWN = M / 'parallel20d/06-headroom-gain-oracle/grid/reference/capture-plan.json'
RATE = 48000
FRAMES = 124800
MID_ON, SIDE_ON, OFF = 9600, 48000, 115200
LATE = (67200, 115200)
FREQUENCIES = (29, 43, 73, 113, 173, 269, 419, 653, 1019, 1583,
               2467, 3833, 5953, 9241, 14341, 20011)
KNEES = ('Hard ', 'Soft ')
SPEEDS = (1., 25.)
AMPLITUDE = 1. / 4096.


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def schema():
    spec = importlib.util.spec_from_file_location('_w037_schema', SCHEMA)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def quantize(values):
    result = np.asarray(np.rint(np.asarray(values, float) * 65536) / 65536,
                        dtype=np.float32)
    result[result == 0] = np.float32(0.)
    return result


def expected_mid():
    result = np.zeros(FRAMES, np.float32)
    t = np.arange(OFF - MID_ON, dtype=np.float64) / RATE
    result[MID_ON:OFF] = quantize(.25 * np.sin(2 * np.pi * 1000 * t))
    return result


def expected_side(probe):
    result = np.zeros(FRAMES, np.float32)
    if probe:
        t = np.arange(OFF - SIDE_ON, dtype=np.float64) / RATE
        wave = np.zeros(len(t), np.float64)
        for j, frequency in enumerate(FREQUENCIES):
            phase = -np.pi * j * (j - 1) / len(FREQUENCIES)
            wave += AMPLITUDE * np.sin(2 * np.pi * frequency * t + phase)
        result[SIDE_ON:OFF] = quantize(wave)
    return result


def source(probe):
    mid, side = expected_mid(), expected_side(probe)
    x = np.stack((mid + side, mid - side), axis=1)
    x[x == 0] = np.float32(0.)
    assert np.array_equal(((x[:, 0] + x[:, 1]) * .5).view(np.uint32), mid.view(np.uint32))
    assert np.array_equal((x[:, 0].astype(float) + x[:, 1].astype(float)) * .5, mid.astype(float))
    assert np.array_equal((x[:, 0].astype(float) - x[:, 1].astype(float)) * .5, side.astype(float))
    assert not np.signbit(x[x == 0]).any()
    return x


def cases(destination):
    C = schema()
    result = []
    for knee in KNEES:
        for speed in SPEEDS:
            pair = f'w037-steady-side-r048000-{knee.strip().lower()}-s{int(speed):03d}'
            for probe in (False, True):
                kind = 'probe' if probe else 'control'
                name = pair + '-' + kind
                p = dict(bypass=False, threshold=-42., auto_gain='Manual ', output=-12.,
                         speed=speed, knee=knee, priority=0., tilt=0., mix=100.,
                         priority_freq=1000., priority_type='Bell ', priority_on_off='Off ')
                normalized = C.normalized(p)
                windows = dict(full=[0, FRAMES], silence=[0, MID_ON],
                    mid_attack20ms=[MID_ON, MID_ON + 960],
                    mid_attack100ms=[MID_ON, MID_ON + 4800],
                    mid_only_preprobe=[MID_ON, SIDE_ON],
                    side_attack20ms=[SIDE_ON, SIDE_ON + 960],
                    side_attack100ms=[SIDE_ON, SIDE_ON + 4800],
                    side_active=[SIDE_ON, OFF], late_spectrum=list(LATE), tail=[OFF, FRAMES])
                result.append(dict(name=name, pair=pair, kind=kind, probe=probe,
                    rate=RATE, frames=FRAMES, knee=knee, speed=speed,
                    bounds=[0, FRAMES], controls=[p], windows=windows,
                    input=str(destination / 'inputs' / (name + '.npy')),
                    input_f32=str(destination / 'inputs' / (name + '.f32')),
                    expected_normalized_readbacks=[normalized],
                    actual_exposed_core_controls=[C.inverse(normalized, p)],
                    matched_control=pair + '-control', side_event=SIDE_ON,
                    mid_on=MID_ON, off=OFF))
    return result


def payload(destination, proposal_hash):
    return dict(reference_component='IDX LIVE Intelligent Dynamics Stereo',
        reference_bundle='/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3',
        reviewer_plan_sha256=proposal_hash, cases=cases(destination))


def validate_casewise():
    C, known = schema(), json.loads(KNOWN.read_text())
    rows = []
    for c in cases(Path('ROOT_CAPTURE_DIR').resolve()):
        with tempfile.TemporaryDirectory(prefix='w037-schema-', dir=R) as temp:
            directory = Path(temp)
            x = source(c['probe'])
            ip, raw = directory / 'input.npy', directory / 'input.f32'
            np.save(ip, x)
            x.tofile(raw)
            p = payload(Path('UNMATERIALIZED'), 'preparing-root-proposal')
            p['cases'] = [dict(c, input=str(ip), input_f32=str(raw))]
            check = C.validate(p, known)
            assert check['all_cases_valid'], check
            rows.append(dict(name=c['name'], valid=True, frames=FRAMES,
                input_npy_sha256=sha(ip), input_raw_sha256=sha(raw),
                mid32_uint32_exact=True, mid64_exact=True, side64_exact=True,
                positive_zero_canonical=True, source_peak=float(np.max(abs(x))),
                side_nonzero_samples=int(np.count_nonzero(expected_side(c['probe'])))))
        assert not directory.exists()
    failed_directory = None
    try:
        with tempfile.TemporaryDirectory(prefix='w037-failure-', dir=R) as temp:
            failed_directory = Path(temp)
            source(True).tofile(failed_directory / 'transient.f32')
            raise RuntimeError('intentional cleanup preflight')
    except RuntimeError as e:
        assert str(e) == 'intentional cleanup preflight'
    assert failed_directory is not None and not failed_directory.exists()
    write(R / 'PROPOSAL-SCHEMA-VALIDATION.json', dict(complete=True, cases=rows,
        all8_valid=len(rows) == 8 and all(c['valid'] for c in rows),
        maximum_simultaneously_materialized_audio_cases=1,
        all_temporary_audio_removed=True, cleanup_on_intentional_failure_pass=True,
        new_reference_calls=0, schema_helper_sha256=sha(SCHEMA),
        known_good_payload_sha256=sha(KNOWN)))


def materialize(destination):
    f = json.loads((R / 'ORACLE-PROPOSAL-FREEZE.json').read_text())
    assert f['generator_sha256'] == sha(__file__)
    assert not destination.exists()
    destination.mkdir()
    (destination / 'inputs').mkdir()
    p = payload(destination, sha(R / 'ORACLE-PROPOSAL-FREEZE.json'))
    original = json.loads((R / 'PROPOSAL-SCHEMA-VALIDATION.json').read_text())
    for c, e in zip(p['cases'], original['cases']):
        x = source(c['probe'])
        np.save(c['input'], x)
        x.tofile(c['input_f32'])
        assert c['name'] == e['name']
        assert sha(c['input']) == e['input_npy_sha256']
        assert sha(c['input_f32']) == e['input_raw_sha256']
        del x
    check = schema().validate(p, json.loads(KNOWN.read_text()))
    assert check['all_cases_valid'] and check['cases'] == 8, check
    write(destination / 'capture-plan.json', p)
    write(destination / 'SCHEMA.json', check)
    write(destination / 'PREPARATION.json', dict(complete=True,
        root_only_reference_acquisition=True, plugin_loaded=False,
        frozen_worker_proposal_sha256=sha(R / 'ORACLE-PROPOSAL-FREEZE.json'),
        capture_plan_sha256=sha(destination / 'capture-plan.json'),
        new_reference_budget=8, unique_input_waveforms=2,
        note='Root alone retains acquisition inputs/reference outputs; worker tests use one temporary case at a time.'))
    print(str(destination / 'capture-plan.json'))


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validate-casewise', action='store_true')
    parser.add_argument('--destination', type=Path)
    args = parser.parse_args()
    if args.validate_casewise:
        validate_casewise()
    elif args.destination:
        materialize(args.destination.resolve())
    else:
        parser.error('Choose --validate-casewise or root-only --destination')
