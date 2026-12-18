"""Source-frozen envelope-edge direction diagnostic. No audio is written."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import hashlib
import json
import math
import shutil
import numpy as np

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(name, value):
    with (ROOT / name).open('x') as stream:
        stream.write(json.dumps(value, indent=2, allow_nan=False) + '\n')


def envelope(rate):
    # Exact original freeze_probes.py expression; no output-derived edge finding.
    t = np.arange(2 * rate) / rate
    return np.select([(t >= .2) & (t < .65), (t >= .65) & (t < .95),
                      (t >= .95) & (t < 1.25), (t >= 1.6) & (t < 1.9)],
                     [1., .2, 1.7, .7], default=0.)


def source_input(rate):
    t = np.arange(2 * rate) / rate
    env = envelope(rate)
    return np.stack([
        (.17 * np.sin(2 * np.pi * 89 * t) + .11 * np.sin(2 * np.pi * 739 * t + .13)
         + .06 * np.sin(2 * np.pi * 3271 * t - .17)) * env,
        (.15 * np.sin(2 * np.pi * 117 * t + .23) + .10 * np.sin(2 * np.pi * 941 * t - .11)
         + .05 * np.sin(2 * np.pi * 5939 * t + .29)) * env], axis=1).astype(np.float32)


def edges(rate):
    env = envelope(rate)
    return [dict(frame=int(i), time_seconds=float(i / rate), before=float(env[i - 1]),
                 after=float(env[i]), direction='rising' if env[i] > env[i - 1] else 'falling')
            for i in np.flatnonzero(np.diff(env)) + 1]


def metric(y, ref):
    y, ref = np.asarray(y, np.float64), np.asarray(ref, np.float64)
    error = y - ref
    ee = float(np.sum(error * error, dtype=np.float64))
    re = float(np.sum(ref * ref, dtype=np.float64))
    norm = math.sqrt(re)
    rr = math.sqrt(ee) / max(norm, 1e-20)
    peak = float(np.max(np.abs(error)))
    return dict(frames=int(len(y)), channel_samples=int(y.size), error_energy=ee,
                reference_energy=re, absolute_rms=math.sqrt(ee / y.size),
                reference_rms=math.sqrt(re / ref.size), relative_rms=rr, peak_error=peak,
                strict=bool(rr <= 1e-4 and peak <= 1e-4), reference_zero_energy=re == 0.,
                relative_rms_defined=re > 0., relative_rms_denominator=max(norm, 1e-20),
                relative_rms_denominator_floored=norm < 1e-20)


def measure(y, ref, bounds, full):
    yy = np.concatenate([y[a:z] for a, z in bounds])
    rr = np.concatenate([ref[a:z] for a, z in bounds])
    value = dict(bounds=bounds, **metric(yy, rr))
    for energy in ['error_energy', 'reference_energy']:
        value['fraction_of_full_' + energy] = value[energy] / full[energy] if full[energy] else None
    value['fraction_of_full_frames'] = value['frames'] / full['frames']
    return value


def safe_ratio(a, b):
    return a / b if b != 0. else None


def engineering():
    # Independent, known piecewise-constant reference and known error envelope.
    # At 1kHz, three100ms rising windows have ref2/error.4; falling ref1/error.1.
    rate = 1000
    es = edges(rate)
    ref = np.ones((2 * rate, 2), dtype=np.float64)
    err = np.zeros_like(ref)
    for edge in es:
        a, z = edge['frame'], edge['frame'] + 100
        if edge['direction'] == 'rising':
            ref[a:z] = 2.
            err[a:z] = .4
        else:
            err[a:z] = .1
    y = ref + err
    full = metric(y, ref)
    got = {}
    for direction, expected_re, expected_ee, expected_rr in [
            ('rising', 2400., 96., .2), ('falling', 600., 6., .1)]:
        bounds = [[e['frame'], e['frame'] + 100] for e in es if e['direction'] == direction]
        value = measure(y, ref, bounds, full)
        assert value['frames'] == 300 and value['channel_samples'] == 600
        assert abs(value['reference_energy'] - expected_re) <= 1e-11
        assert abs(value['error_energy'] - expected_ee) <= 1e-11
        assert abs(value['relative_rms'] - expected_rr) <= 1e-14
        got[direction] = value
        for b in range(5):
            bb = [[a + 20 * b, a + 20 * (b + 1)] for a, _ in bounds]
            v = measure(y, ref, bb, full)
            assert v['frames'] == 60 and v['channel_samples'] == 120
            assert abs(v['relative_rms'] - expected_rr) <= 1e-14
    silent = metric(np.ones((7, 2)), np.zeros((7, 2)))
    assert silent['reference_zero_energy'] and not silent['relative_rms_defined']
    assert silent['relative_rms_denominator_floored']
    assert len(es) == 6 and [e['frame'] for e in es] == [200, 650, 950, 1250, 1600, 1900]
    assert [e['direction'] for e in es] == ['rising', 'falling'] * 3
    # Exercise strict finite serialization, including undefined reference flags.
    json.dumps(dict(got=got, silent=silent), allow_nan=False)
    return dict(all_pass=True, known_envelope_rate=rate, known_rising_relative_rms=.2,
                known_falling_relative_rms=.1, known_error_energy_ratio=16.,
                known_reference_energy_ratio=4., five_bins_per_edge=True,
                zero_reference_flags_checked=True, transient_arrays_in_memory_only=True)


def contrast(rising, falling):
    rr_ratio = safe_ratio(rising['relative_rms'], falling['relative_rms'])
    ee_ratio = safe_ratio(rising['error_energy'], falling['error_energy'])
    direction = None
    if rr_ratio is not None and ee_ratio is not None:
        if rr_ratio >= 2. and ee_ratio >= 2.:
            direction = 'rising'
        elif rr_ratio <= .5 and ee_ratio <= .5:
            direction = 'falling'
    return dict(rising_over_falling_relative_rms=rr_ratio,
                rising_over_falling_error_energy=ee_ratio,
                rising_over_falling_reference_energy=safe_ratio(rising['reference_energy'], falling['reference_energy']),
                dominant_direction_under_registered_gate=direction)


def run():
    plan = read(ROOT / 'PLAN-FREEZE.json')
    assert shutil.disk_usage(ROOT).free >= 4 * 1024 ** 3
    for path, expected in plan['pins'].items():
        assert sha(path) == expected, path
    eng = engineering()
    write('ENGINEERING.json', eng)
    accepted = {c['name']: c for c in read(plan['accepted_run'])['candidate_cases']}
    cases = []
    for case in plan['cases']:
        rate = case['rate']
        assert edges(rate) == case['edges']
        x = np.load(case['input'], allow_pickle=False)
        y = np.load(case['accepted_E056_output'], allow_pickle=False)
        ref = np.load(case['reference'], allow_pickle=False)
        assert x.shape == y.shape == ref.shape == (case['frames'], 2)
        assert all(np.isfinite(a).all() for a in [x, y, ref])
        assert np.array_equal(x, source_input(rate)), 'Original source reconstruction mismatch'
        full = metric(y, ref)
        for key in ['absolute_rms', 'relative_rms', 'peak_error']:
            expected = accepted[case['name']]['candidate'][key]
            assert abs(full[key] - expected) <= max(1e-12, abs(expected) * 1e-11)
        row = dict(case=case['name'], rate=rate, full=full, source_input_bitexact=True,
                   original_windows=[dict(w, **metric(y[w['bounds'][0]:w['bounds'][1]],
                                                       ref[w['bounds'][0]:w['bounds'][1]]))
                                     for w in case['original_windows']],
                   unexpected_clipping={str(t): int(np.count_nonzero((np.abs(y.astype(float)) >= t)
                                                & (np.abs(ref.astype(float)) < .9)))
                                        for t in [.989999, .99]}, edges=[], directions={})
        for edge in case['edges']:
            a = edge['frame']
            value = dict(edge, first100ms=measure(y, ref, [[a, a + rate // 10]], full), bins=[])
            for b in range(5):
                value['bins'].append(dict(bin_index=b, elapsed_ms=[20 * b, 20 * (b + 1)],
                    **measure(y, ref, [[a + rate * b // 50, a + rate * (b + 1) // 50]], full)))
            row['edges'].append(value)
        for direction in ['rising', 'falling']:
            matched = [e for e in case['edges'] if e['direction'] == direction]
            bounds = [[e['frame'], e['frame'] + rate // 10] for e in matched]
            value = dict(edge_count=len(matched), first100ms=measure(y, ref, bounds, full), bins=[])
            for b in range(5):
                bb = [[e['frame'] + rate * b // 50, e['frame'] + rate * (b + 1) // 50] for e in matched]
                value['bins'].append(dict(bin_index=b, elapsed_ms=[20 * b, 20 * (b + 1)],
                                         **measure(y, ref, bb, full)))
            row['directions'][direction] = value
        row['direction_contrast'] = contrast(*(row['directions'][d]['first100ms'] for d in ['rising', 'falling']))
        row['bin_contrasts'] = [dict(bin_index=b, elapsed_ms=[20 * b, 20 * (b + 1)],
            **contrast(*(row['directions'][d]['bins'][b] for d in ['rising', 'falling']))) for b in range(5)]
        transition_bounds = [[e['frame'], e['frame'] + rate // 10] for e in case['edges']]
        row['all_transitions100ms'] = measure(y, ref, transition_bounds, full)
        row['fixed_interiors'] = measure(y, ref, case['interior_bounds'], full)
        complement = []
        at = 0
        for a, z in transition_bounds:
            if at < a:
                complement.append([at, a])
            at = z
        if at < len(y):
            complement.append([at, len(y)])
        row['outside_transitions'] = measure(y, ref, complement, full)
        assert abs(row['all_transitions100ms']['error_energy'] + row['outside_transitions']['error_energy']
                   - full['error_energy']) <= max(1e-12, full['error_energy'] * 1e-12)
        cases.append(row)
        del x, y, ref
    direction = [c['direction_contrast']['dominant_direction_under_registered_gate'] for c in cases]
    supported = direction[0] is not None and all(d == direction[0] for d in direction)
    crossrate = {}
    for key in ['rising_over_falling_relative_rms', 'rising_over_falling_error_energy',
                'rising_over_falling_reference_energy']:
        values = [c['direction_contrast'][key] for c in cases]
        crossrate[key] = dict(minimum=min(values), maximum=max(values),
                              max_over_min_minus_one=max(values) / min(values) - 1.)
    result = dict(complete=True, worker='W009', experiment_count=1, type='fixed mechanism diagnostic',
        baseline='accepted current-main E056', case_count=len(cases),
        source_family_count=1, total_edges=18, rising_edges=9, falling_edges=9,
        total_full_frames=sum(c['full']['frames'] for c in cases),
        total_edge_bin_records=sum(sum(len(e['bins']) for e in c['edges']) for c in cases),
        primary_hypothesis=plan['primary_hypothesis'], hypothesis_supported=supported,
        verdict='SUPPORTED_DIRECTIONAL_ASYMMETRY' if supported else 'NOT_SUPPORTED_BY_REGISTERED_GATE',
        registered_dominant_direction=direction[0] if supported else None,
        crossrate_contrasts=crossrate, cases=cases, engineering=eng['all_pass'],
        new_plugin_calls=0, new_core_renders=0, audio_files_written=0, candidate_source_edits=0,
        all_original_full_streams_scored=True, original_named_windows_retained=True,
        gain_time_phase_fits=0, promotion_eligible=False, fresh_acceptance=False,
        audible_identity_established=False, limitations=plan['limitations'])
    for path, expected in plan['pins'].items():
        assert sha(path) == expected, path
    write('RESULT.json', result)
    print(json.dumps(dict(verdict=result['verdict'], contrasts=[dict(case=c['case'], **c['direction_contrast'])
                                                             for c in cases]), allow_nan=False))


if __name__ == '__main__':
    run()
