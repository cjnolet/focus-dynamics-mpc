"""Frozen W018 scalar-only model preflight and root-capture analysis."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import argparse
import ast
import datetime
import hashlib
import itertools
import json
import math
import shutil

import numpy as np

R = Path(__file__).resolve().parent
ROOT = R.parent
sys.path.insert(0, str(ROOT))
import common as C
import prepare_payload as P

HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
LIBRARIES = dict(E056=ROOT / 'libcurrent-main.dylib',
                 W010=ROOT / 'W010-bypass-gain-clock/libcandidate.dylib')
PAIRS = tuple(itertools.combinations(P.HISTORIES, 2))
FLOOR = .001


def sha_array(a):
    return hashlib.sha256(a.tobytes()).hexdigest()


def mid(a):
    return (a[:, 0].astype(float) + a[:, 1].astype(float)) * .5


def side(a):
    return (a[:, 0].astype(float) - a[:, 1].astype(float)) * .5


def scalar_metric(a, b):
    aa, bb = [float(v) for v in a], [float(v) for v in b]
    error = [x - y for x, y in zip(aa, bb)]
    ep, rp = math.fsum(x*x for x in error), math.fsum(x*x for x in bb)
    return dict(absolute_rms=math.sqrt(ep / len(error)),
                relative_rms=math.sqrt(ep) / max(math.sqrt(rp), 1e-20),
                peak_error=max(abs(x) for x in error))


def kernel(probe, control, event):
    return (side(probe[event:]) - side(control[event:])) / P.AMPLITUDE


def bound(probe, control, event):
    # Four stored binary32 values, each assigned a half-ULP interval.
    u = np.spacing(np.abs(probe[event:])).astype(float)
    v = np.spacing(np.abs(control[event:])).astype(float)
    return np.sum(u + v, axis=1) / (4 * P.AMPLITUDE)


def features(k):
    assert len(k) > 960 and np.isfinite(k).all()
    nz = np.flatnonzero(k != 0)
    significant = np.flatnonzero(np.abs(k) > 1e-8)
    first = k[:64]
    tail = k[64:]
    return dict(h0=float(k[0]), first64_l2=float(np.linalg.norm(first)),
                first64_signed_sum=float(np.sum(first)),
                first64_peak=float(np.max(np.abs(first))),
                first64_peak_index=int(np.argmax(np.abs(first))),
                first64_min=float(np.min(first)), first64_max=float(np.max(first)),
                longtail_l2=float(np.linalg.norm(tail)),
                longtail_peak=float(np.max(np.abs(tail))),
                longtail_peak_index=int(np.argmax(np.abs(tail))) + 64,
                remaining_l2=float(np.linalg.norm(k)),
                first_exact_nonzero_offset=int(nz[0]) if len(nz) else None,
                last_exact_nonzero_offset=int(nz[-1]) if len(nz) else None,
                first_above_1e8_offset=int(significant[0]) if len(significant) else None,
                last_above_1e8_offset=int(significant[-1]) if len(significant) else None,
                sha256_float64_private_kernel=sha_array(k))


def contrasts(kernels):
    result = []
    for offset in P.OFFSETS:
        for a, b in PAIRS:
            ka, ua = kernels[(a, offset)]
            kb, ub = kernels[(b, offset)]
            e = ka - kb
            rounding = ua + ub
            windows = {}
            for label, lo, hi in [('first64', 0, 64), ('longtail', 64, len(e)),
                                   ('all_remaining', 0, len(e))]:
                ee, rr = e[lo:hi], rounding[lo:hi]
                mm = C.metric(ka[lo:hi], kb[lo:hi])
                windows[label] = dict(**mm,
                    normalized_contrast_peak=float(np.max(np.abs(ee))),
                    output_side_contrast_peak=float(np.max(np.abs(ee))) * P.AMPLITUDE,
                    max_binary32_representation_bound=float(np.max(rr)),
                    normalized_physical_floor=FLOOR,
                    rounding_guarded_excess_peak=float(np.max(np.abs(ee) - rr - FLOOR)),
                    taps_exceeding_gate=int(np.count_nonzero(np.abs(ee) > FLOOR + rr)),
                    practical_invariance_pass=bool(np.all(np.abs(ee) <= FLOOR + rr)))
            independent = scalar_metric(ka[:64], kb[:64])
            delta = max(abs(independent[k] - windows['first64'][k]) for k in independent)
            assert delta <= 2e-12
            result.append(dict(histories=[a, b], side_offset=offset, windows=windows,
                               independent_first64=independent,
                               independent_numpy_max_delta=delta))
    assert len(result) == 9
    return dict(all9_first64_practical_invariance=all(
                    q['windows']['first64']['practical_invariance_pass'] for q in result),
                first64_noninvariant_contrasts=sum(
                    not q['windows']['first64']['practical_invariance_pass'] for q in result),
                all9_longtail_practical_invariance=all(
                    q['windows']['longtail']['practical_invariance_pass'] for q in result),
                rows=result)


def render(Core, library, c, x, block=128):
    pieces, latencies = [], []
    with Core(library, c['rate']) as h:
        for a, z, p in zip(c['bounds'], c['bounds'][1:], c['actual_exposed_core_controls']):
            before = int(h.lib.focus_core_latency(h.handle))
            for at in range(a, z, block):
                pieces.append(h.process(x[at:min(at + block, z)], p))
            after = int(h.lib.focus_core_latency(h.handle))
            latencies.append(dict(frame=a, before=before, after=after))
    y = np.concatenate(pieces)
    assert y.shape == x.shape and y.dtype == np.float32 and np.isfinite(y).all()
    assert all(v['before'] == v['after'] == 0 for v in latencies)
    return y, latencies


def case_score(y, r, c):
    cc = dict(c, windows=[dict(label=k, kind='named', bounds=v, quantity='stereo')
                          for k, v in c['windows'].items()])
    return C.score(y, r, cc)


def synthetic():
    for history in P.HISTORIES:
        control = P.source(history, None)
        assert np.all(side(control) == 0)
        for offset in P.OFFSETS:
            x = P.source(history, offset)
            k = kernel(x, control, P.LEAVE + offset)
            assert k[0] == 1 and np.count_nonzero(k) == 1
            assert np.array_equal(mid(x), mid(control))
    reference = np.asarray([.25 * .8**i for i in range(64)], float)
    changed = reference.copy()
    changed[0] += .01
    delta = max(abs(C.metric(changed, reference)[k] - scalar_metric(changed, reference)[k])
                for k in ('absolute_rms', 'relative_rms', 'peak_error'))
    assert delta <= 2e-15
    assert not bool(.001 > FLOOR + 0)
    assert bool(.001000001 > FLOOR + 0)
    assert not bool(.001000001 > FLOOR + .000000002)
    value = dict(complete=True, source_orthogonality_checks=9,
                 known_impulse_kernel_exact=True, metric_max_delta=delta,
                 invariance_gate_boundary_checks=3, strict_json_serialization=True,
                 new_reference_calls=0, candidate_audio_saved=False)
    json.dumps(value, allow_nan=False)
    return value


def verify_frozen():
    f = C.read(R / 'ORACLE-PROPOSAL-FREEZE.json')
    for path, expected in f['pins'].items():
        assert C.sha(path) == expected, path
    assert C.sha(R / 'prepare_payload.py') == f['generator_sha256']
    assert shutil.disk_usage(R).free > 4 * 1024**3
    return f


def run(capture=None):
    f = verify_frozen()
    host = C.module(HOST, '_w018_core')
    case_list = P.cases(Path('UNMATERIALIZED'))
    host_rows = {}
    reference_pins = {}
    if capture is not None:
        payload = C.read(capture / 'capture-plan.json')
        assert payload['reviewer_plan_sha256'] == C.sha(R / 'ORACLE-PROPOSAL-FREEZE.json')
        case_list = payload['cases']
        report = C.read(capture / 'HOST-REPORT.json')
        assert report['complete'] and report['component'] == payload['reference_component']
        host_rows = {q['name']: q for q in report['cases']}
        assert len(host_rows) == len(case_list) == 12
        reference_pins = {str(capture / 'capture-plan.json'): C.sha(capture / 'capture-plan.json'),
                          str(capture / 'HOST-REPORT.json'): C.sha(capture / 'HOST-REPORT.json')}
        for c in case_list:
            raw = capture / host_rows[c['name']]['output']
            reference_pins[str(raw)] = C.sha(raw)
            reference_pins[c['input']] = C.sha(c['input'])
            reference_pins[c['input_f32']] = C.sha(c['input_f32'])
        C.dump(R / 'REFERENCE-EXECUTION-FREEZE.json', dict(
            complete=True, frozen_before_scientific_output_values=True,
            proposal_sha256=C.sha(R / 'ORACLE-PROPOSAL-FREEZE.json'), pins=reference_pins))
    versions = tuple(LIBRARIES) + (('reference',) if capture else ())
    kernels = {v: {} for v in versions}
    controls = {v: {} for v in versions}
    control = {}
    rows = []
    reference_mid_valid = True
    for c in case_list:
        generated = P.source(c['history'], c['side_offset'])
        if capture:
            x = np.load(c['input'], allow_pickle=False)
            raw_x = np.fromfile(c['input_f32'], np.float32).reshape(-1, 2)
            assert np.array_equal(x.view(np.uint32), generated.view(np.uint32))
            assert np.array_equal(x.view(np.uint32), raw_x.view(np.uint32))
            hr = host_rows[c['name']]
            assert hr['reported_latency_samples'] == 0
            assert len(hr['events']) == len(c['controls'])
            for event, expected in zip(hr['events'], c['expected_normalized_readbacks']):
                assert event['reported_latency_before_segment'] == event['reported_latency_after_segment'] == 0
                assert all(np.float32(event['readbacks'][k]['normalized_readback']) == np.float32(v)
                           for k, v in expected.items())
        else:
            x = generated
        output, latency = {}, {}
        parity = {}
        for v, library in LIBRARIES.items():
            output[v], latency[v] = render(host.Core, library, c, x)
            other, _ = render(host.Core, library, c, x, 37)
            parity[v] = bool(np.array_equal(output[v].view(np.uint32), other.view(np.uint32)))
            assert parity[v]
        if capture:
            output['reference'] = np.fromfile(capture / hr['output'], np.float32).reshape(-1, 2)
            assert output['reference'].shape == x.shape and np.isfinite(output['reference']).all()
        row = dict(name=c['name'], history=c['history'], side_offset=c['side_offset'],
                   source_mid32_mid64_side64_guards=True, block37_128_uint32_exact=parity,
                   model_api_latency=latency, source_sha256=sha_array(x),
                   output_sha256={v: sha_array(y) for v, y in output.items()},
                   output_peak={v: float(np.max(np.abs(y))) for v, y in output.items()})
        if capture:
            row['original_full_and_all_declared_windows'] = {
                v: case_score(y, output['reference'], c) for v, y in output.items() if v != 'reference'}
        if c['side_offset'] is None:
            control = {v: y for v, y in output.items()}
            for v, y in output.items():
                controls[v][c['history']] = y
        else:
            row['side_probe'] = {}
            for v, y in output.items():
                q = control[v]
                k = kernel(y, q, c['side_event'])
                u = bound(y, q, c['side_event'])
                kernels[v][(c['history'], c['side_offset'])] = (k, u)
                mid_delta = float(np.max(np.abs(mid(y) - mid(q))))
                pre_delta = float(np.max(np.abs(y[:c['side_event']].astype(float) - q[:c['side_event']].astype(float))))
                row['side_probe'][v] = dict(features=features(k), output_mid_invariance_peak=mid_delta,
                                           mid_invariance_pass=mid_delta <= 1e-8,
                                           pre_probe_stereo_difference_peak=pre_delta,
                                           max_binary32_kernel_representation_bound=float(np.max(u)))
                if v == 'reference':
                    reference_mid_valid &= mid_delta <= 1e-8 and pre_delta == 0
            if capture:
                kr, _ = kernels['reference'][(c['history'], c['side_offset'])]
                for v in LIBRARIES:
                    kv, _ = kernels[v][(c['history'], c['side_offset'])]
                    row['side_probe'][v]['reference_kernel_comparison'] = {
                        name: C.metric(kv[a:z], kr[a:z]) for name, a, z in
                        [('first64', 0, 64), ('longtail', 64, len(kv)), ('all_remaining', 0, len(kv))]}
        rows.append(row)
        print(c['name'], 'finite/API0/block37', flush=True)
    history = {v: contrasts(k) for v, k in kernels.items()}
    control_contrasts = {}
    for v in versions:
        control_contrasts[v] = [dict(histories=[a, b],
            postexit_mid=C.metric(mid(controls[v][a])[P.LEAVE:], mid(controls[v][b])[P.LEAVE:]),
            postexit_stereo=C.metric(controls[v][a][P.LEAVE:], controls[v][b][P.LEAVE:]))
            for a, b in PAIRS]
    result = dict(complete=True, worker='W018', reference_evaluated=bool(capture),
                  new_reference_calls_by_worker=0, reference_streams_analyzed=12 if capture else 0,
                  model_streams=24, block_parity_comparisons=24,
                  cases=rows, history_contrasts=history,
                  control_history_postexit_diagnostics=control_contrasts,
                  reference_differential_interpretation_guards_pass=reference_mid_valid if capture else None,
                  frozen_primary='All9 reference first64 contrasts invariant within .001 + propagated halfULP per tap.',
                  primary_reference_history_invariance=(history['reference']['all9_first64_practical_invariance']
                                                       if capture and reference_mid_valid else None),
                  candidate_audio_saved=False, dense_kernel_vectors_saved=False,
                  source_candidate_created=False, promotion_eligible=False,
                  scope='Mechanism identification only. No candidate, fresh acceptance, internal architecture, audibility, native/ARM/UI/state/hardware claim.',
                  proposal_sha256=C.sha(R / 'ORACLE-PROPOSAL-FREEZE.json'), reference_pins=reference_pins)
    C.dump(R / ('REFERENCE-RESULT.json' if capture else 'MODEL-PREFLIGHT-RESULT.json'), result)
    print('W018_ANALYSIS_COMPLETE', bool(capture), flush=True)


if __name__ == '__main__':
    ast.parse(Path(__file__).read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--synthetic', action='store_true')
    parser.add_argument('--models', action='store_true')
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    if args.synthetic:
        C.dump(R / 'SYNTHETIC-PREFLIGHT.json', synthetic())
    elif args.models:
        run()
    elif args.reference:
        run(args.reference.resolve())
    else:
        parser.error('Choose --synthetic, --models, or --reference CAPTURE_DIRECTORY')
