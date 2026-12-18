"""Independent scalar math.fsum reducer; no vectorized metric implementation."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import hashlib
import json
import math
import numpy as np

ROOT = Path(__file__).resolve().parent


def scalar_metric(y, reference, bounds):
    positions = [(a, z) for a, z in bounds]
    count = sum((z - a) * 2 for a, z in positions)
    ee = math.fsum((float(y[n, ch]) - float(reference[n, ch])) ** 2
                   for a, z in positions for n in range(a, z) for ch in range(2))
    re = math.fsum(float(reference[n, ch]) ** 2
                   for a, z in positions for n in range(a, z) for ch in range(2))
    peak = max(abs(float(y[n, ch]) - float(reference[n, ch]))
               for a, z in positions for n in range(a, z) for ch in range(2))
    return dict(frames=count // 2, channel_samples=count, error_energy=ee, reference_energy=re,
                absolute_rms=math.sqrt(ee / count), reference_rms=math.sqrt(re / count),
                relative_rms=math.sqrt(ee) / max(math.sqrt(re), 1e-20), peak_error=peak)


def rows(case):
    yield 'full', case['full'], [[0, case['full']['frames']]]
    for i, w in enumerate(case['original_windows']):
        yield 'original_window_' + str(i), w, [w['bounds']]
    for i, edge in enumerate(case['edges']):
        yield 'edge_' + str(i), edge['first100ms'], edge['first100ms']['bounds']
        for b in edge['bins']:
            yield 'edge_' + str(i) + '_bin_' + str(b['bin_index']), b, b['bounds']
    for direction, value in case['directions'].items():
        yield direction, value['first100ms'], value['first100ms']['bounds']
        for b in value['bins']:
            yield direction + '_bin_' + str(b['bin_index']), b, b['bounds']
    for label in ['all_transitions100ms', 'fixed_interiors', 'outside_transitions']:
        yield label, case[label], case[label]['bounds']


def main():
    plan = json.loads((ROOT / 'PLAN-FREEZE.json').read_text())
    for path, expected in plan['pins'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected, path
    result = json.loads((ROOT / 'RESULT.json').read_text())
    maximum_absolute_delta = {}
    records = 0
    for saved, source in zip(result['cases'], plan['cases']):
        expected_frames = [source['rate'] * n // 100 for n in [20, 65, 95, 125, 160, 190]]
        assert [e['frame'] for e in source['edges']] == expected_frames
        assert [e['direction'] for e in source['edges']] == ['rising', 'falling'] * 3
        assert [(e['before'], e['after']) for e in source['edges']] == [
            (0., 1.), (1., .2), (.2, 1.7), (1.7, 0.), (0., .7), (.7, 0.)]
        y = np.load(source['accepted_E056_output'], allow_pickle=False)
        ref = np.load(source['reference'], allow_pickle=False)
        ee = {}
        for label, expected, bounds in rows(saved):
            actual = scalar_metric(y, ref, bounds)
            for key, value in actual.items():
                delta = abs(value - expected[key])
                maximum_absolute_delta[key] = max(maximum_absolute_delta.get(key, 0.), delta)
                assert delta <= max(1e-12, 1e-12 * abs(expected[key])), (saved['case'], label, key, delta)
            ee[label] = actual['error_energy']
            records += 1
        # Independent interval cardinality, disjointness and energy partition checks.
        seen = set()
        for edge in source['edges']:
            a = edge['frame']
            samples = set(range(a, a + source['rate'] // 10))
            assert not (samples & seen)
            seen |= samples
        assert len(seen) == 3 * source['rate'] // 5
        assert abs(ee['rising'] + ee['falling'] - ee['all_transitions100ms']) <= 1e-10
        assert abs(ee['all_transitions100ms'] + ee['outside_transitions'] - ee['full']) <= 1e-10
        # Original E056 full metrics were not recomputed by the independent runner.
        for threshold in [.989999, .99]:
            count = sum(abs(float(y[n, ch])) >= threshold and abs(float(ref[n, ch])) < .9
                        for n in range(len(y)) for ch in range(2))
            assert count == saved['unexpected_clipping'][str(threshold)]
        del y, ref
    # Separate hand-constructed scalar-only known envelope (not run.py engineering).
    fake_ref = [[2., 2.]] * 3 + [[1., 1.]] * 3
    fake_y = [[2.4, 2.4]] * 3 + [[1.1, 1.1]] * 3
    class Index:
        def __init__(self, values):
            self.values = values
        def __getitem__(self, index):
            return self.values[index[0]][index[1]]
    ar = scalar_metric(Index(fake_y), Index(fake_ref), [[0, 3]])
    af = scalar_metric(Index(fake_y), Index(fake_ref), [[3, 6]])
    assert abs(ar['relative_rms'] - .2) < 1e-14
    assert abs(af['relative_rms'] - .1) < 1e-14
    assert abs(ar['error_energy'] / af['error_energy'] - 16.) < 1e-12
    audit = dict(complete=True, independent_implementation='same worker; scalar Python math.fsum',
                 all_pass=True, metric_records_checked=records, source_cases_checked=len(plan['cases']),
                 maximum_absolute_delta=maximum_absolute_delta, interval_counts_and_partition_pass=True,
                 independent_clipping_counts_pass=True, independent_synthetic_known_envelope_pass=True,
                 no_new_audio_or_core_or_plugin_execution=True,
                 result_sha256=hashlib.sha256((ROOT / 'RESULT.json').read_bytes()).hexdigest())
    with (ROOT / 'AUDIT.json').open('x') as stream:
        stream.write(json.dumps(audit, indent=2, allow_nan=False) + '\n')
    print(json.dumps(audit, allow_nan=False))


if __name__ == '__main__':
    main()
