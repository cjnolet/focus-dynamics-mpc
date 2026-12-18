"""W018 root-only procedural acquisition materializer; never loads a plugin."""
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
FRAMES = 91200
TONE_ON, ENTER, LEAVE, TONE_OFF = 9600, 24000, 57600, 76800
AMPLITUDE = 1.0 / 64.0
HISTORIES = ('continue1k', 'zero', 'tone4k')
OFFSETS = (0, 48, 960)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open('x') as f:
        f.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def schema():
    spec = importlib.util.spec_from_file_location('_w018_schema', SCHEMA)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def quantized_tone(frequency):
    t = np.arange(TONE_OFF - TONE_ON, dtype=np.float64) / RATE
    y = np.asarray(np.rint(.25 * np.sin(2 * np.pi * frequency * t) * 65536) / 65536,
                   dtype=np.float32)
    y[y == 0] = np.float32(0.0)
    return y


def expected_mid(history):
    assert history in HISTORIES
    mid = np.zeros(FRAMES, np.float32)
    mid[TONE_ON:TONE_OFF] = quantized_tone(1000)
    if history == 'zero':
        mid[ENTER:LEAVE] = np.float32(0.0)
    elif history == 'tone4k':
        mid[ENTER:LEAVE] = quantized_tone(4000)[ENTER - TONE_ON:LEAVE - TONE_ON]
    mid[mid == 0] = np.float32(0.0)
    return mid


def source(history, offset):
    mid = expected_mid(history)
    side = np.zeros(FRAMES, np.float32)
    if offset is not None:
        assert offset in OFFSETS
        side[LEAVE + offset] = np.float32(AMPLITUDE)
    x = np.stack((mid + side, mid - side), axis=1)
    x[x == 0] = np.float32(0.0)
    mid32 = np.asarray((x[:, 0] + x[:, 1]) * .5, np.float32)
    mid64 = (x[:, 0].astype(float) + x[:, 1].astype(float)) * .5
    side64 = (x[:, 0].astype(float) - x[:, 1].astype(float)) * .5
    assert np.array_equal(mid32.view(np.uint32), mid.view(np.uint32))
    assert np.array_equal(mid64, mid.astype(float))
    assert np.array_equal(side64, side.astype(float))
    assert not np.signbit(x[x == 0]).any()
    return x


def cases(destination):
    C = schema()
    result = []
    for history in HISTORIES:
        stem = 'w018-bypass-history-r048000-' + history
        for offset in (None,) + OFFSETS:
            kind = 'control' if offset is None else f'side{offset:04d}'
            name = stem + '-' + kind
            p = dict(bypass=False, threshold=-42., auto_gain='Manual ', output=-12.,
                     speed=1., knee='Hard ', priority=0., tilt=0., mix=100.,
                     priority_freq=1000., priority_type='Bell ', priority_on_off='Off ')
            controls = [p, dict(p, bypass=True), dict(p)]
            normalized = [C.normalized(q) for q in controls]
            windows = dict(full=[0, FRAMES], silence=[0, TONE_ON],
                           active_pre=[TONE_ON, ENTER], bypass=[ENTER, LEAVE],
                           bypass_first20ms=[ENTER, ENTER + 960],
                           bypass_last20ms=[LEAVE - 960, LEAVE],
                           exit_first64=[LEAVE, LEAVE + 64],
                           exit_first1ms=[LEAVE, LEAVE + 48],
                           exit_first20ms=[LEAVE, LEAVE + 960],
                           exit_first100ms=[LEAVE, LEAVE + 4800],
                           exit_active=[LEAVE, TONE_OFF], tail=[TONE_OFF, FRAMES])
            if offset is not None:
                event = LEAVE + offset
                windows.update(side_first64=[event, event + 64],
                               side_first20ms=[event, event + 960],
                               side_longtail=[event + 64, FRAMES],
                               side_all_remaining=[event, FRAMES])
            result.append(dict(name=name, rate=RATE, frames=FRAMES,
                               bounds=[0, ENTER, LEAVE, FRAMES], controls=controls,
                               windows=windows, input=str(destination / 'inputs' / (name + '.npy')),
                               input_f32=str(destination / 'inputs' / (name + '.f32')),
                               expected_normalized_readbacks=normalized,
                               actual_exposed_core_controls=[C.inverse(n, q) for n, q in zip(normalized, controls)],
                               history=history, kind=kind, side_offset=offset,
                               side_event=None if offset is None else LEAVE + offset,
                               side_amplitude=AMPLITUDE, matched_control=stem + '-control',
                               tone_on=TONE_ON, tone_off=TONE_OFF,
                               bypass_enter=ENTER, bypass_leave=LEAVE))
    return result


def payload(destination, proposal_hash):
    return dict(reference_component='IDX LIVE Intelligent Dynamics Stereo',
                reference_bundle='/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3',
                reviewer_plan_sha256=proposal_hash, cases=cases(destination))


def validate_casewise():
    C = schema()
    known = json.loads(KNOWN.read_text())
    rows = []
    common = expected_mid('continue1k')
    for c in cases(Path('ROOT_CAPTURE_DIR').resolve()):
        mid = expected_mid(c['history'])
        assert np.array_equal(mid[:ENTER].view(np.uint32), common[:ENTER].view(np.uint32))
        assert np.array_equal(mid[LEAVE:].view(np.uint32), common[LEAVE:].view(np.uint32))
        with tempfile.TemporaryDirectory(prefix='w018-schema-', dir=R) as temp:
            directory = Path(temp)
            x = source(c['history'], c['side_offset'])
            ip, raw = directory / 'input.npy', directory / 'input.f32'
            np.save(ip, x)
            x.tofile(raw)
            local = dict(c, input=str(ip), input_f32=str(raw))
            p = payload(Path('UNMATERIALIZED'), 'preparing-root-proposal')
            p['cases'] = [local]
            check = C.validate(p, known)
            assert check['all_cases_valid'], check
            rows.append(dict(name=c['name'], valid=True, frames=FRAMES,
                             input_npy_sha256=sha(ip), input_raw_sha256=sha(raw),
                             mid32_uint32_exact=True, mid64_exact=True, side64_exact=True,
                             positive_zero_canonical=True, outside_bypass_mid_identical=True,
                             source_peak=float(np.max(np.abs(x))),
                             side_nonzero_samples=int(c['side_event'] is not None)))
        assert not directory.exists()
    # Exercise cleanup on an intentional failure as well as the twelve successes.
    failed_directory = None
    try:
        with tempfile.TemporaryDirectory(prefix='w018-failure-', dir=R) as temp:
            failed_directory = Path(temp)
            source('continue1k', 0).tofile(failed_directory / 'transient.f32')
            raise RuntimeError('intentional cleanup preflight')
    except RuntimeError as e:
        assert str(e) == 'intentional cleanup preflight'
    assert failed_directory is not None and not failed_directory.exists()
    write(R / 'PROPOSAL-SCHEMA-VALIDATION.json', dict(
        complete=True, cases=rows, all12_valid=len(rows) == 12 and all(r['valid'] for r in rows),
        maximum_simultaneously_materialized_audio_cases=1, all_temporary_audio_removed=True,
        cleanup_on_intentional_failure_pass=True, new_reference_calls=0,
        schema_helper_sha256=sha(SCHEMA), known_good_payload_sha256=sha(KNOWN)))


def materialize(destination):
    f = json.loads((R / 'ORACLE-PROPOSAL-FREEZE.json').read_text())
    assert f['generator_sha256'] == sha(__file__)
    assert not destination.exists()
    destination.mkdir()
    (destination / 'inputs').mkdir()
    p = payload(destination, sha(R / 'ORACLE-PROPOSAL-FREEZE.json'))
    original = json.loads((R / 'PROPOSAL-SCHEMA-VALIDATION.json').read_text())
    for c, e in zip(p['cases'], original['cases']):
        x = source(c['history'], c['side_offset'])
        np.save(c['input'], x)
        x.tofile(c['input_f32'])
        assert c['name'] == e['name']
        assert sha(c['input']) == e['input_npy_sha256']
        assert sha(c['input_f32']) == e['input_raw_sha256']
        del x
    check = schema().validate(p, json.loads(KNOWN.read_text()))
    assert check['all_cases_valid'] and check['cases'] == 12, check
    write(destination / 'capture-plan.json', p)
    write(destination / 'SCHEMA.json', check)
    write(destination / 'PREPARATION.json', dict(
        complete=True, root_only_reference_acquisition=True, plugin_loaded=False,
        frozen_worker_proposal_sha256=sha(R / 'ORACLE-PROPOSAL-FREEZE.json'),
        capture_plan_sha256=sha(destination / 'capture-plan.json'),
        new_reference_budget=12, unique_inputs=12,
        note='Persistent private acquisition input/output retention is root-owned; validation used one transient case at a time.'))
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
