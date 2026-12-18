"""Independent raw scalar trig/fsum audit, casewise, no saved audio."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import argparse
import importlib.util
import math
import numpy as np
import analyze_direction as D

R, W037 = D.R, D.W037
CAPTURE = R.parent / 'oracle06-steady-side-spectrum/reference'
RATE, START, STOP = 48000, 67200, 115200


def coefficient(values, frequency):
    # Independent of W037 numpy dot/exp: time division before tau multiply,
    # separate real/imaginary scalar math.fsum reductions.
    scale = math.tau * frequency
    re = math.fsum(float(v) * math.cos(scale * ((START + j) / RATE)) for j, v in enumerate(values))
    im = math.fsum(-float(v) * math.sin(scale * ((START + j) / RATE)) for j, v in enumerate(values))
    return complex(re, im) * (2. / len(values))


def side(q):
    return (q[:, 0].astype(float) - q[:, 1].astype(float)) * .5


def fixture():
    frequency = 22011
    known = complex(2e-5, -8e-6)
    values = [known.real * math.cos(math.tau * frequency * (n / RATE))
              - known.imag * math.sin(math.tau * frequency * (n / RATE)) for n in range(START, STOP)]
    delta = abs(coefficient(values, frequency) - known)
    assert delta < 2e-12
    # Separately derive radial/angular without angle or complex-magnitude subtraction.
    delta_max = 0.
    for i in range(1, 12):
        a, b = complex(i * 1e-7, (i - 3) * 2e-7), complex((i - 4) * 3e-7, -i * 1e-7)
        atom = D.atom(a, b)
        angular = abs(a) * abs(b) - (a.real * b.real + a.imag * b.imag)
        delta_max = max(delta_max, abs(atom['angular_error_power'] - angular))
    assert delta_max < 1e-25
    return dict(complete=True, raw_known_complex_delta=delta,
                independent_cartesian_dot_identity_max_delta=delta_max, scientific_values_read=False)


def render(Core, library, c, x):
    chunks = []
    with Core(library, c['rate']) as h:
        for start, stop, controls in zip(c['bounds'], c['bounds'][1:], c['actual_exposed_core_controls']):
            assert int(h.lib.focus_core_latency(h.handle)) == 0
            for at in range(start, stop, 128):
                chunks.append(h.process(x[at:min(at + 128, stop)], controls))
            assert int(h.lib.focus_core_latency(h.handle)) == 0
    return np.concatenate(chunks)


def run():
    plan = D.verify()
    original = D.read(W037 / 'RESULT.json')
    scientific = D.read(R / 'SCALAR-RESULT.json')
    payload = D.read(CAPTURE / 'capture-plan.json')
    hr = {q['name']: q for q in D.read(CAPTURE / 'HOST-REPORT.json')['cases']}
    cases = {q['name']: q for q in original['cases']}
    pairs = {q['pair']: q for q in original['matched_pairs']}
    source = Path(plan['host'])
    spec = importlib.util.spec_from_file_location('_w044_audit_host', source)
    host = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(host)
    audited, coefficient_count = [], 0
    global_delta, global_power_delta = 0., 0.
    for c in payload['cases']:
        if not c['probe']:
            continue
        control_name = c['pair'] + '-control'
        # Stored exact onset null establishes all-zero E056 control SIDE, so
        # the permitted four probe rerenders suffice for differential SIDE audit.
        assert cases[control_name]['output_onsets']['E056']['SIDE']['0.0']['first_index'] is None
        x = np.load(c['input'], allow_pickle=False)
        y = render(host.Core, Path(plan['library']), c, x)
        assert D.hashlib.sha256(y.tobytes()).hexdigest() == cases[c['name']]['output_sha256']['E056']
        ref = np.fromfile(CAPTURE / hr[c['name']]['output'], np.float32).reshape(-1, 2)
        control_ref = np.fromfile(CAPTURE / hr[control_name]['output'], np.float32).reshape(-1, 2)
        signals = dict(E056=side(y)[START:STOP], reference=(side(ref) - side(control_ref))[START:STOP],
                       input=side(x)[START:STOP])
        stored = pairs[c['pair']]['late_spectrum']['coefficients']
        per_signal_max, current, reference = {}, [], []
        for label, signal in signals.items():
            maximum = 0.
            for q in stored:
                z = coefficient(signal, q['frequency_hz'])
                old = complex(q[label]['real'], q[label]['imag'])
                delta = abs(z - old)
                assert delta <= 2e-12, (c['name'], label, q['frequency_hz'], delta)
                maximum = max(maximum, delta)
                coefficient_count += 1
                if label == 'E056':
                    current.append(z)
                elif label == 'reference':
                    reference.append(z)
            per_signal_max[label] = maximum
        scalar_pair = next(p for p in scientific['pairs'] if p['pair'] == c['pair'])
        checks = {}
        for group in ('carriers', 'modulation_bins', 'all_declared_bins'):
            selected = [k for k, q in enumerate(stored) if group == 'all_declared_bins' or
                        q['declared_carrier' if group == 'carriers' else 'modulation_sideband']]
            radial = math.fsum(.5 * (abs(current[k]) - abs(reference[k]))**2 for k in selected)
            # Independent angular form: |F||R| - Cartesian dot(F,R).
            angular = math.fsum(abs(current[k]) * abs(reference[k])
                - (current[k].real * reference[k].real + current[k].imag * reference[k].imag)
                for k in selected)
            excess = math.fsum(.5 * (abs(current[k]) - abs(reference[k]))**2 for k in selected
                               if abs(current[k]) > abs(reference[k]))
            expected = scalar_pair['groups'][group]
            dp = max(abs(radial - expected['radial_error_power']),
                     abs(angular - expected['angular_error_power']),
                     abs(excess - expected['directions']['excess']['radial_error_power']))
            assert dp <= 1e-18, (group, dp)
            global_power_delta = max(global_power_delta, dp)
            checks[group] = dict(radial_error_power=radial, angular_error_power=angular,
                excess_radial_error_power=excess, maximum_saved_power_delta=dp)
        global_delta = max(global_delta, *per_signal_max.values())
        audited.append(dict(pair=c['pair'], probe_output_hash_matches_W037=True,
            control_SIDE_exact_zero_pinned=True, raw128_API_latency_zero=True,
            coefficients_per_signal=len(stored), signal_coefficient_max_deltas=per_signal_max,
            groups=checks))
        del x, y, ref, control_ref, signals
        print('audited', c['pair'], flush=True)
    assert len(audited) == 4 and coefficient_count == 948
    D.verify()
    D.write(R / 'RAW-FOURIER-AUDIT.json', dict(complete=True, all_pass=True,
        immutable_model_probe_rerenders=4, coefficients_audited=coefficient_count,
        maximum_complex_delta=global_delta, maximum_power_delta=global_power_delta,
        pairs=audited, new_reference_calls=0, audio_arrays_saved=False,
        outputs_discarded_casewise=True, primary_W037_scalars_unchanged=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--synthetic', action='store_true')
    args = parser.parse_args()
    if args.synthetic:
        D.write(R / 'AUDIT-SYNTHETIC.json', fixture())
    else:
        run()
