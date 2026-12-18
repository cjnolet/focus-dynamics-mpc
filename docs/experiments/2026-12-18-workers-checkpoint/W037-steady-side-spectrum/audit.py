"""Independent scalar metric/carrier audit; never changes frozen W037 science."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import argparse
import datetime
import hashlib
import json
import math

import numpy as np

R = Path(__file__).resolve().parent
sys.path.insert(0, str(R.parent))
import common as C
import prepare_payload as P
import analyze as A


def metric(y, reference):
    a = [float(v) for v in np.asarray(y).flat]
    b = [float(v) for v in np.asarray(reference).flat]
    error = [x - z for x, z in zip(a, b)]
    ep = math.fsum(e * e for e in error)
    rp = math.fsum(r * r for r in b)
    return dict(absolute_rms=math.sqrt(ep / len(error)),
        relative_rms=math.sqrt(ep) / max(math.sqrt(rp), 1e-20),
        peak_error=max(abs(e) for e in error))


def coefficient(values, frequency):
    # Separate implementation/order: sample seconds first, math.tau multiplication.
    angles = [math.tau * frequency * (n / P.RATE) for n in range(*P.LATE)]
    real = math.fsum(float(v) * math.cos(p) for v, p in zip(values, angles))
    imag = math.fsum(-float(v) * math.sin(p) for v, p in zip(values, angles))
    return complex(real, imag) * (2. / len(values))


def fixture():
    f = 5953
    c = complex(.0002, -.0007)
    y = [c.real * math.cos(math.tau * f * (n / P.RATE))
         - c.imag * math.sin(math.tau * f * (n / P.RATE)) for n in range(*P.LATE)]
    delta = abs(coefficient(y, f) - c)
    assert delta <= 1e-12
    assert metric([1., -2., 3.], [2., -1., 2.])['absolute_rms'] == 1.
    return dict(complete=True, known_coefficient_delta=delta,
                independent_metric_fixture_pass=True, no_scientific_outputs_read=True)


def run(capture):
    A.verify_frozen()
    frozen = C.read(R / 'AUDIT-FREEZE.json')
    assert C.sha(__file__) == frozen['audit_sha256']
    result = C.read(R / 'REFERENCE-RESULT.json')
    execution = C.read(R / 'REFERENCE-EXECUTION-FREEZE.json')
    for p, expected in execution['pins'].items():
        assert C.sha(p) == expected, p
    payload = C.read(capture / 'capture-plan.json')
    host_report = C.read(capture / 'HOST-REPORT.json')
    host_rows = {c['name']: c for c in host_report['cases']}
    rows = {c['name']: c for c in result['cases']}
    pairs = {p['pair']: p for p in result['matched_pairs']}
    core = C.module(A.HOST, '_w037_audit_core')
    metric_count, metric_delta, coefficient_delta, power_delta = 0, 0., 0., 0.
    audited_pairs = []
    control = {}
    for c in payload['cases']:
        x = np.load(c['input'], allow_pickle=False)
        y, _ = A.render(core.Core, c, x)
        reference = np.fromfile(capture / host_rows[c['name']]['output'], np.float32).reshape(-1, 2)
        assert A.sha_array(y) == rows[c['name']]['output_sha256']['E056']
        records = rows[c['name']]['original_full_and_all_declared_windows']['records']
        expected_windows = [(0, P.FRAMES)] + [tuple(w) for w in c['windows'].values()]
        assert len(records) == len(expected_windows)
        for record, (a, z) in zip(records, expected_windows):
            independent = metric(y[a:z], reference[a:z])
            delta = max(abs(independent[k] - record[k]) for k in independent)
            assert delta <= 2e-12, (c['name'], record['label'], delta)
            metric_delta = max(metric_delta, delta)
            metric_count += 1
        outputs = dict(E056=y, reference=reference)
        if not c['probe']:
            control = outputs
            continue
        pair = pairs[c['pair']]
        coefficients = {q['frequency_hz']: q for q in pair['late_spectrum']['coefficients']}
        a, z = P.LATE
        signals = {v: A.side(q)[a:z] - A.side(control[v])[a:z] for v, q in outputs.items()}
        signals['input'] = P.expected_side(True)[a:z]
        complex_values = {v: [] for v in signals}
        local_max = 0.
        for f in P.FREQUENCIES:
            for v, signal in signals.items():
                value = coefficient(signal, f)
                stored = coefficients[f][v]
                delta = abs(value - complex(stored['real'], stored['imag']))
                assert delta <= 2e-12, (c['pair'], v, f, delta)
                coefficient_delta = max(coefficient_delta, delta)
                local_max = max(local_max, delta)
                complex_values[v].append(value)
        radial = math.fsum(.5 * (abs(u) - abs(v))**2
                           for u, v in zip(complex_values['E056'], complex_values['reference']))
        angular = math.fsum(2. * abs(u) * abs(v) * math.sin(.5 * math.atan2((u * v.conjugate()).imag,
                           (u * v.conjugate()).real))**2
                           for u, v in zip(complex_values['E056'], complex_values['reference']))
        carrier = pair['late_spectrum']['carriers']
        local_power_delta = max(abs(radial - carrier['radial_error_power']),
                                abs(angular - carrier['angular_error_power']))
        assert local_power_delta <= 1e-18
        power_delta = max(power_delta, local_power_delta)
        audited_pairs.append(dict(pair=c['pair'], carriers=16, signals=3,
            independent_complex_coefficient_max_delta=local_max,
            radial_angular_power_max_delta=local_power_delta))
    assert metric_count == 88 and len(audited_pairs) == 4
    for p, expected in execution['pins'].items():
        assert C.sha(p) == expected, p
    A.verify_frozen()
    C.dump(R / 'AUDIT.json', dict(complete=True, metric_records=metric_count,
        independent_math_fsum_metric_max_delta=metric_delta,
        carrier_coefficients=4 * 3 * 16,
        independent_complex_coefficient_max_delta=coefficient_delta,
        radial_angular_power_max_delta=power_delta, pairs=audited_pairs,
        all_pass=True, new_reference_calls=0, no_audio_arrays_saved=True,
        original_scientific_gates_unchanged=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture', action='store_true')
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    if args.fixture:
        C.dump(R / 'AUDIT-SYNTHETIC.json', fixture())
        C.dump(R / 'AUDIT-FREEZE.json', dict(complete=True,
            created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            frozen_before_audit_scientific_values=True, audit_sha256=C.sha(__file__),
            fixture_sha256=C.sha(R / 'AUDIT-SYNTHETIC.json'),
            scope='Independent full/named scalar metrics and16 carrier coefficients/power split; no gate/model changes.'))
    elif args.reference:
        run(args.reference.resolve())
    else:
        parser.error('Choose --fixture or --reference DIRECTORY')
