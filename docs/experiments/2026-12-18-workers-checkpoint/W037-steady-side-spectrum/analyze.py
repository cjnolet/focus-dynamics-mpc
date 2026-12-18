"""Frozen W037 scalar-only model preflight and raw complex spectrum analysis."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import argparse
import ast
import hashlib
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
LIBRARY = ROOT / 'libcurrent-main.dylib'
OFFSETS = (-4000, -2000, 2000, 4000)
SIDEBAND_ORIGINS = tuple((f, o, f + o, abs(f + o)) for f in P.FREQUENCIES
                        for o in OFFSETS if 0 < abs(f + o) < P.RATE / 2)
SIDEBANDS = tuple(sorted(set(q[3] for q in SIDEBAND_ORIGINS) - set(P.FREQUENCIES)))
MEASURED = tuple(sorted(set(P.FREQUENCIES) | set(SIDEBANDS)))


def sha_array(a):
    return hashlib.sha256(a.tobytes()).hexdigest()


def mid(a):
    return (a[:, 0].astype(float) + a[:, 1].astype(float)) * .5


def side(a):
    return (a[:, 0].astype(float) - a[:, 1].astype(float)) * .5


def complex_record(z):
    return dict(real=float(z.real), imag=float(z.imag), magnitude=float(abs(z)),
                phase_degrees=float(np.angle(z, deg=True)) if abs(z) > 1e-12 else None,
                phase_defined=bool(abs(z) > 1e-12))


def coefficients(signal, frequencies=MEASURED, start=P.LATE[0]):
    """c(f)=2/N sum y[n] exp(-i2pi*f*n/Fs), ORIGINAL absolute sample n."""
    n = np.arange(start, start + len(signal), dtype=np.float64)
    y = np.asarray(signal, np.float64)
    return np.asarray([2. * np.dot(y, np.exp(-2j * np.pi * f * n / P.RATE)) / len(y)
                       for f in frequencies], np.complex128)


def scalar_coefficients(signal, frequencies=MEASURED, start=P.LATE[0]):
    """Independent scalar trigonometry and math.fsum, no NumPy dot/exp reduction."""
    values = [float(x) for x in signal]
    result = []
    for f in frequencies:
        angles = [2. * math.pi * f * (start + j) / P.RATE for j in range(len(values))]
        real = math.fsum(x * math.cos(t) for x, t in zip(values, angles))
        imag = -math.fsum(x * math.sin(t) for x, t in zip(values, angles))
        result.append(complex(2. * real / len(values), 2. * imag / len(values)))
    return np.asarray(result, np.complex128)


def decomposition(y, ref, frequencies, zy=None, zr=None):
    if zy is None:
        zy, zr = coefficients(y, frequencies), coefficients(ref, frequencies)
    radial = .5 * (np.abs(zy) - np.abs(zr))**2
    angular = 2. * np.abs(zy) * np.abs(zr) * np.sin(.5 * np.angle(zy * np.conj(zr)))**2
    error = .5 * np.abs(zy - zr)**2
    raw_power = float(np.mean((np.asarray(y, float) - np.asarray(ref, float))**2))
    total, radial_total, angular_total = map(float, (np.sum(error), np.sum(radial), np.sum(angular)))
    outside = raw_power - total
    assert outside >= -max(1e-20, raw_power * 1e-10), (outside, raw_power)
    return dict(raw_error_power=raw_power, projected_error_power=total,
        radial_error_power=radial_total, angular_error_power=angular_total,
        residual_outside_declared_bins_power=outside,
        projected_fraction_of_raw_error=total / raw_power if raw_power else None,
        radial_fraction_of_projected_error=radial_total / total if total else None,
        angular_fraction_of_projected_error=angular_total / total if total else None,
        identity_max_power_delta=float(np.max(abs(radial + angular - error))),
        per_frequency=[dict(frequency_hz=f,
            radial_error_power=float(radial[k]), angular_error_power=float(angular[k]),
            complex_coefficient_error_power=float(error[k]),
            phase_difference_degrees=float(np.angle(zy[k] * np.conj(zr[k]), deg=True))
                if abs(zy[k]) > 1e-12 and abs(zr[k]) > 1e-12 else None,
            phase_defined=bool(abs(zy[k]) > 1e-12 and abs(zr[k]) > 1e-12))
            for k, f in enumerate(frequencies)])


def primary_gate(d):
    # These gates were selected prospectively, not tuned to W037 outputs.
    resolvable = d['projected_error_power'] >= 1e-16
    carrier_share = d['projected_fraction_of_raw_error']
    angular_share = d['angular_fraction_of_projected_error']
    return dict(carrier_error_rms_at_least_1e8=bool(resolvable),
        carriers_at_least_half_raw_error=bool(carrier_share is not None and carrier_share >= .5),
        angular_share_at_least_75_percent=bool(angular_share is not None and angular_share >= .75),
        angular_dominance_pass=bool(resolvable and carrier_share is not None and carrier_share >= .5
                                    and angular_share is not None and angular_share >= .75))


def spectrum(x, y, ref):
    a, z = P.LATE
    xx, yy, rr = x[a:z], y[a:z], ref[a:z]
    zx, zy, zr = [coefficients(v) for v in (xx, yy, rr)]
    carrier_indices = [MEASURED.index(f) for f in P.FREQUENCIES]
    side_indices = [MEASURED.index(f) for f in SIDEBANDS]
    carrier = decomposition(yy, rr, P.FREQUENCIES, zy[carrier_indices], zr[carrier_indices])
    all_bins = decomposition(yy, rr, MEASURED, zy, zr)
    carrier['primary_gate'] = primary_gate(carrier)
    input_power = float(np.mean(xx**2))
    input_carrier_power = float(.5 * np.sum(abs(zx[carrier_indices])**2))
    input_sideband_power = float(.5 * np.sum(abs(zx[side_indices])**2))
    independent = {}
    max_delta = 0.
    # Independently verify all16 scientific carriers for input, current and reference.
    for label, signal, projected in [('input', xx, zx), ('E056', yy, zy), ('reference', rr, zr)]:
        scalar = scalar_coefficients(signal, P.FREQUENCIES)
        delta = float(np.max(abs(scalar - projected[carrier_indices])))
        assert delta <= 2e-12, (label, delta)
        independent[label] = dict(carriers=16, maximum_complex_coefficient_delta=delta)
        max_delta = max(max_delta, delta)
    rows = []
    for k, f in enumerate(MEASURED):
        defined = abs(zx[k]) > 1e-12
        rows.append(dict(frequency_hz=f, declared_carrier=f in P.FREQUENCIES,
            modulation_sideband=f in SIDEBANDS,
            input=complex_record(zx[k]), E056=complex_record(zy[k]), reference=complex_record(zr[k]),
            ratio_denominator_above_1e12=bool(defined),
            E056_over_input=complex_record(zy[k] / zx[k]) if defined else None,
            reference_over_input=complex_record(zr[k] / zx[k]) if defined else None))
    return dict(bounds=list(P.LATE), metric=C.metric(yy, rr), carriers=carrier,
        carriers_and_declared_modulation_bins=all_bins,
        sideband_error_power=float(.5 * np.sum(abs(zy[side_indices] - zr[side_indices])**2)),
        input_quantization_spurs=dict(total_power=input_power, carrier_power=input_carrier_power,
            outside_carriers_power=input_power - input_carrier_power,
            declared_modulation_bins_power=input_sideband_power,
            outside_all_declared_bins_power=input_power - input_carrier_power - input_sideband_power),
        coefficients=rows, independent_math_fsum_carrier_check=independent,
        independent_maximum_complex_coefficient_delta=max_delta,
        ratio_is_descriptive_not_pure_LTI_proof=True,
        raw_absolute_time_no_waveform_shift_gain_fit_phase_fit_or_rescaling=True)


def onset(signal, origin=0):
    q = np.asarray(signal, float)
    rows = {}
    for eps in (0., 1e-8):
        ix = np.flatnonzero(abs(q) > eps)
        first, last = (int(ix[0]), int(ix[-1])) if len(ix) else (None, None)
        rows[str(eps)] = dict(first_index=first, last_index=last,
            first_offset_from_declared_input_event=None if first is None else first - origin)
    return rows


def render(Core, c, x, block=128):
    pieces, latencies = [], []
    with Core(LIBRARY, c['rate']) as h:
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


def case_score(y, ref, c):
    cc = dict(c, windows=[dict(label=k, kind='named', bounds=v, quantity='stereo')
                         for k, v in c['windows'].items()])
    return C.score(y, ref, cc)


def synthetic():
    assert len(P.FREQUENCIES) == 16 and len(set(MEASURED)) == len(MEASURED)
    assert all(isinstance(f, int) and 0 < f < P.RATE / 2 for f in MEASURED)
    assert len(range(*P.LATE)) == P.RATE
    # Integer bins, one complete second, no DC/Nyquist or +/- duplicates imply
    # exact real sine/cosine orthogonality mathematically, including signed terms.
    signed_bins = list(MEASURED) + [-f for f in MEASURED]
    assert len(set(f % P.RATE for f in signed_bins)) == len(signed_bins)
    n = np.arange(*P.LATE, dtype=np.float64)
    phase = np.linspace(-1.3, 1.9, len(MEASURED))
    amplitude = np.linspace(.0001, .001, len(MEASURED))
    known = amplitude * np.exp(1j * phase)
    signal = np.zeros(P.RATE, float)
    for f, a, p in zip(MEASURED, amplitude, phase):
        signal += a * np.cos(2 * np.pi * f * n / P.RATE + p)
    observed, scalar = coefficients(signal), scalar_coefficients(signal)
    known_delta = float(np.max(abs(observed - known)))
    scalar_delta = float(np.max(abs(scalar - observed)))
    assert known_delta <= 3e-10 and scalar_delta <= 2e-12
    radial = decomposition(.7 * signal, signal, MEASURED)
    assert radial['angular_error_power'] <= 1e-24
    angular_signal = np.zeros(P.RATE, float)
    for f, a, p in zip(MEASURED, amplitude, phase):
        angular_signal += a * np.cos(2 * np.pi * f * n / P.RATE + p + .2)
    angular = decomposition(angular_signal, signal, MEASURED)
    assert angular['radial_error_power'] <= 1e-24
    assert abs(radial['residual_outside_declared_bins_power']) <= 1e-18
    assert abs(angular['residual_outside_declared_bins_power']) <= 1e-18
    assert radial['identity_max_power_delta'] <= 1e-20
    assert angular['identity_max_power_delta'] <= 1e-20
    gate_fixture = dict(projected_error_power=1e-16, projected_fraction_of_raw_error=.5,
                        angular_fraction_of_projected_error=.75)
    assert primary_gate(gate_fixture)['angular_dominance_pass']
    for key in gate_fixture:
        q = dict(gate_fixture)
        q[key] = float(np.nextafter(q[key], -math.inf))
        assert not primary_gate(q)['angular_dominance_pass']
    value = dict(complete=True, measured_frequency_count=len(MEASURED),
        declared_carriers=len(P.FREQUENCIES), unique_modulation_bins=len(SIDEBANDS),
        known_complex_coefficients_pass=True, known_coefficient_max_error=known_delta,
        independent_math_fsum_coefficient_max_delta=scalar_delta,
        complete_second_integer_bin_signed_orthogonality=True,
        pure_radial_angular_and_power_identity_pass=True,
        primary_gate_boundary_checks=4, strict_json_serialization=True,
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
    host = C.module(HOST, '_w037_core')
    case_list = P.cases(Path('UNMATERIALIZED'))
    host_rows, reference_pins = {}, {}
    if capture is not None:
        payload = C.read(capture / 'capture-plan.json')
        assert payload['reviewer_plan_sha256'] == C.sha(R / 'ORACLE-PROPOSAL-FREEZE.json')
        case_list = payload['cases']
        report = C.read(capture / 'HOST-REPORT.json')
        assert report['complete'] and report['component'] == payload['reference_component']
        host_rows = {q['name']: q for q in report['cases']}
        assert len(host_rows) == len(case_list) == 8
        reference_pins = {str(capture / name): C.sha(capture / name)
                          for name in ('capture-plan.json', 'HOST-REPORT.json')}
        for c in case_list:
            for path in (capture / host_rows[c['name']]['output'], Path(c['input']), Path(c['input_f32'])):
                reference_pins[str(path)] = C.sha(path)
        C.dump(R / 'REFERENCE-EXECUTION-FREEZE.json', dict(complete=True,
            frozen_before_scientific_output_values=True,
            proposal_sha256=C.sha(R / 'ORACLE-PROPOSAL-FREEZE.json'), pins=reference_pins))
    rows, pair_rows, control = [], [], {}
    for c in case_list:
        generated = P.source(c['probe'])
        if capture:
            x = np.load(c['input'], allow_pickle=False)
            raw_x = np.fromfile(c['input_f32'], np.float32).reshape(-1, 2)
            assert np.array_equal(x.view(np.uint32), generated.view(np.uint32))
            assert np.array_equal(x.view(np.uint32), raw_x.view(np.uint32))
            hr = host_rows[c['name']]
            assert hr['reported_latency_samples'] == 0 and len(hr['events']) == 1
            for event, expected in zip(hr['events'], c['expected_normalized_readbacks']):
                assert event['reported_latency_before_segment'] == event['reported_latency_after_segment'] == 0
                assert all(np.float32(event['readbacks'][k]['normalized_readback']) == np.float32(v)
                           for k, v in expected.items())
        else:
            x = generated
        y, latency = render(host.Core, c, x)
        alternate, _ = render(host.Core, c, x, 37)
        parity = bool(np.array_equal(y.view(np.uint32), alternate.view(np.uint32)))
        assert parity
        outputs = dict(E056=y)
        if capture:
            outputs['reference'] = np.fromfile(capture / hr['output'], np.float32).reshape(-1, 2)
            assert outputs['reference'].shape == x.shape and np.isfinite(outputs['reference']).all()
        row = dict(name=c['name'], pair=c['pair'], probe=c['probe'],
            source_mid32_mid64_side64_guards=True, source_sha256=sha_array(x),
            block37_128_uint32_exact=parity, model_api_latency=latency,
            actual_exposed_core_controls=c['actual_exposed_core_controls'],
            output_sha256={v: sha_array(q) for v, q in outputs.items()},
            output_peak={v: float(np.max(abs(q))) for v, q in outputs.items()},
            output_onsets={v: dict(MID=onset(mid(q), P.MID_ON), SIDE=onset(side(q), P.SIDE_ON))
                           for v, q in outputs.items()})
        if capture:
            row['original_full_and_all_declared_windows'] = case_score(y, outputs['reference'], c)
        if not c['probe']:
            control = outputs
        else:
            pair = dict(pair=c['pair'], knee=c['knee'], speed=c['speed'], guards={},
                        differential_side_onsets={})
            differentials = {}
            for v, q in outputs.items():
                base = control[v]
                mid_delta = float(np.max(abs(mid(q) - mid(base))))
                pre_delta = float(np.max(abs(q[:P.SIDE_ON].astype(float) - base[:P.SIDE_ON].astype(float))))
                pair['guards'][v] = dict(output_mid_invariance_peak=mid_delta,
                    mid_invariance_pass=mid_delta <= 1e-8,
                    pre_probe_stereo_difference_peak=pre_delta,
                    pre_probe_stereo_exact=pre_delta == 0)
                differentials[v] = side(q) - side(base)
                pair['differential_side_onsets'][v] = onset(differentials[v], P.SIDE_ON)
            if capture:
                pair['differential_side_full_and_all_windows'] = {
                    label: C.metric(differentials['E056'][a:z], differentials['reference'][a:z])
                    for label, (a, z) in c['windows'].items()}
                pair['output_mid_full_and_all_windows'] = {
                    label: C.metric(mid(y)[a:z], mid(outputs['reference'])[a:z])
                    for label, (a, z) in c['windows'].items()}
                pair['late_spectrum'] = spectrum(P.expected_side(True), differentials['E056'],
                                                 differentials['reference'])
            pair_rows.append(pair)
        rows.append(row)
        print(c['name'], 'finite/API0/block37', flush=True)
    reference_guards = (all(all(g['mid_invariance_pass'] and g['pre_probe_stereo_exact']
                               for g in p['guards'].values()) for p in pair_rows))
    passing = sum(p['late_spectrum']['carriers']['primary_gate']['angular_dominance_pass']
                  for p in pair_rows) if capture else None
    result = dict(complete=True, worker='W037-steady-side-spectrum', experiment_count=1,
        reference_evaluated=bool(capture), new_reference_calls_by_worker=0,
        reference_streams_analyzed=8 if capture else 0, model_streams=8,
        block_parity_comparisons=8, cases=rows, matched_pairs=pair_rows,
        differential_interpretation_guards_pass=reference_guards,
        primary_angular_dominance_pair_count=passing,
        primary_hypothesis_supported=bool(passing >= 3) if capture and reference_guards else None,
        primary_interpretation_valid=bool(capture and reference_guards),
        verdict=('SUPPORTED_FIXED_ANGULAR_DOMINANCE' if passing >= 3 else 'ANGULAR_DOMINANCE_NOT_SUPPORTED')
                if capture and reference_guards else ('DIFFERENTIAL_GUARD_FAILURE' if capture else 'MODEL_PREFLIGHT_ONLY'),
        frequencies_hz=dict(carriers=list(P.FREQUENCIES), modulation_bins=list(SIDEBANDS),
                            modulation_origins=[list(q) for q in SIDEBAND_ORIGINS]),
        raw_window=list(P.LATE), all_original_full_frames_scored=bool(capture),
        candidate_audio_saved=False, dense_audio_or_kernel_vectors_saved=False,
        source_candidate_created=False, promotion_eligible=False, fresh_acceptance=False,
        scope='Fixed48k late-spectrum mechanism experiment. No gain/time/phase fit, waveform rescaling, pure LTI/internal architecture, audible/native/ARM/state/UI/hardware identity claim.',
        proposal_sha256=C.sha(R / 'ORACLE-PROPOSAL-FREEZE.json'), reference_pins=reference_pins)
    verify_frozen()
    for path, expected in reference_pins.items():
        assert C.sha(path) == expected, path
    C.dump(R / ('REFERENCE-RESULT.json' if capture else 'MODEL-PREFLIGHT-RESULT.json'), result)
    print('W037_ANALYSIS_COMPLETE', bool(capture), result['verdict'], flush=True)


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
        parser.error('Choose --synthetic, --models or root-captured --reference DIRECTORY')
