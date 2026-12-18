"""W088 cached Live Speed plateau discriminator. Never loads a vendor plugin."""
from pathlib import Path
import argparse
import ast
import datetime
import hashlib
import importlib.util
import json
import math
import shutil
import sys

sys.dont_write_bytecode = True
import numpy as np

R = Path(__file__).resolve().parent
W, M = R.parent, R.parent.parent
OLD = M.parent / 'live-combinations-052-20261216/reference-lane/speed-capture26'
CORE_HOST = Path('PRIVATE-WORKTREES/idx-waveform-verification/focus-dynamics-mpc/tools/core_host.py')
COMPONENT = 'IDX LIVE Intelligent Dynamics Stereo'
FAMILIES = ('hard-clean', 'soft-combined')
SAME_INTEGER = ((1., 1.499), (1.501, 2.), (2., 2.499), (2.501, 3.), (3., 3.499), (3.501, 4.))
SAME_TENTH = ((1.499, 1.501), (2.499, 2.501), (3.499, 3.501))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
read = lambda p: json.loads(Path(p).read_text())


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def native(value):
    if isinstance(value, dict):
        return {str(k): native(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [native(v) for v in value]
    if isinstance(value, np.generic):
        return native(value.item())
    return value


def dump(path, value):
    with Path(path).open('x') as stream:
        stream.write(json.dumps(native(value), indent=2, allow_nan=False) + '\n')


def quantize(speed, step):
    # Positive nearest physical grid, ties upward. No selected pair is a tie.
    return float(np.float32(step * math.floor(speed / step + .5)))


def metadata():
    """Read metadata and input bytes only; never decode output samples."""
    plan, host, run = [read(OLD / name) for name in ('capture-plan.json', 'HOST-REPORT.json', 'RUN.json')]
    assert plan['reference_component'] == host['component'] == COMPONENT
    assert host['complete'] and run['complete']
    G = module(M / 'parallel20d/06-headroom-gain-oracle/common.py', '_w088_physical')
    groups = []
    for family in FAMILIES:
        cases = [c for c in plan['cases'] if c['speed_family'] == family]
        assert len(cases) == 13
        base = cases[0]
        common = {k: v for k, v in base['controls'][0].items() if k != 'speed'}
        x = np.load(base['input'], allow_pickle=False)
        assert x.dtype == np.float32 and x.shape == (base['frames'], 2) and np.isfinite(x).all()
        assert np.max(abs(x)) < .9 and np.all(x[:base['rate'] // 50] == 0.)
        normalized_common, actual_common, entries = None, None, []
        for case in cases:
            h = next(v for v in host['cases'] if v['name'] == case['name'])
            record = next(v for v in run['cases'] if v['name'] == case['name'])
            assert case['rate'] == base['rate'] and case['frames'] == base['frames']
            assert case['bounds'] == [0, case['frames']] and len(case['controls']) == len(h['events']) == 1
            assert case['input_sha256'] == base['input_sha256'] == sha(case['input'])
            assert sha(case['input_f32']) == case['input_f32_sha256']
            assert case['controls'][0]['auto_gain'] == 'Manual '
            assert {k: v for k, v in case['controls'][0].items() if k != 'speed'} == common
            assert h['reported_latency_samples'] == record['reported_latency_samples'] == 0
            assert h['rate'] == case['rate'] and h['frames'] == case['frames']
            event = h['events'][0]
            assert event['frame'] == 0
            assert event['reported_latency_before_segment'] == event['reported_latency_after_segment'] == 0
            normalized = G.normalized(case['controls'][0])
            actual_n = {}
            for key, expected in normalized.items():
                row = event['readbacks'][key]
                assert row['physical_request'] == case['controls'][0][key]
                assert np.float32(row['normalized_requested']) == np.float32(expected)
                assert np.float32(row['normalized_readback']) == np.float32(expected)
                actual_n[key] = float(np.float32(row['normalized_readback']))
            actual = G.inverse(actual_n, case['controls'][0])
            nc = {k: v for k, v in actual_n.items() if k != 'speed'}
            ac = {k: v for k, v in actual.items() if k != 'speed'}
            if normalized_common is None:
                normalized_common, actual_common = nc, ac
            assert nc == normalized_common and ac == actual_common
            # The archived host's higher precision public inverse is retained.
            public_speed = event['readbacks']['speed']['inverse_physical_readback']
            assert abs(public_speed - math.exp(actual_n['speed'] * math.log(400.))) < 1e-12
            reference = OLD / h['output']
            assert sha(reference) == record['raw_sha256']
            assert sha(record['reference']) == record['reference_sha256']
            entries.append(dict(name=case['name'], request=case['controls'][0]['speed'],
                normalized_speed=actual_n['speed'], public_inverse_speed=public_speed,
                core_speed=actual['speed'], actual_controls=actual,
                display=event['readbacks']['speed']['display_readback'], reference=str(reference),
                reference_sha256=record['raw_sha256'], reference_npy=record['reference'],
                reference_npy_sha256=record['reference_sha256']))
        by_request = {v['request']: v for v in entries}
        pairs = []
        for kind, selected in (('same_integer', SAME_INTEGER), ('same_tenth', SAME_TENTH)):
            for left, right in selected:
                a, b = by_request[left], by_request[right]
                for step, wanted in ((1., kind == 'same_integer'), (.1, kind == 'same_tenth')):
                    assert (quantize(a['public_inverse_speed'], step) == quantize(b['public_inverse_speed'], step)) == wanted
                pairs.append(dict(kind=kind, left=a['name'], right=b['name'], requests=[left, right]))
        windows = dict(full=[0, base['frames']], zero_prefix=[0, base['rate'] // 50],
            **base['cold_windows'], **base['speed_measurement_windows'])
        groups.append(dict(family=family, rate=base['rate'], frames=base['frames'],
            input=base['input'], input_sha256=base['input_sha256'], input_raw=base['input_f32'],
            input_raw_sha256=base['input_f32_sha256'], windows=windows,
            expected_input_onset=base['rate'] // 50, input_peak=float(np.max(abs(x))),
            entries=entries, pairs=pairs,
            all_non_speed_nominal_normalized_and_inverse_controls_equal=True))
        del x
    return groups


def verify():
    plan = read(R / 'PLAN-FREEZE.json')
    for path, digest in plan['pins'].items():
        assert sha(path) == digest, path
    return plan


def freeze():
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    ast.parse(Path(__file__).read_text())
    json.dumps(native(dict(float=np.float32(1), integer=np.int64(2), boolean=np.bool_(True), null=None)), allow_nan=False)
    groups = metadata()
    dump(R / 'METADATA-PREFLIGHT.json', dict(complete=True, all_pass=True,
        output_audio_samples_decoded=0, component=COMPONENT, API0=True, groups=groups))
    baseline = read(W / 'BASELINE.json')
    paths = [Path(__file__), R / 'METADATA-PREFLIGHT.json', W / 'CHARTER.md',
        W / 'DISPATCH-NOTES.md', W / 'BASELINE.json', W / 'common.py', W / 'libcurrent-main.dylib',
        CORE_HOST, M / 'parallel20d/06-headroom-gain-oracle/common.py',
        M / 'parallel20d/independent-denormal-review/scoped_core.py',
        M / 'parallel20d/independent-denormal-review/libfpcr_scope.dylib',
        M / 'parallel20d/root-fresh-speed/RESULTS.json',
        M / 'parallel20d/18-precision-interactions/REPORT.md',
        OLD.parent / 'prepare_development.py']
    paths.extend(OLD / name for name in ('CAPTURE-FREEZE.json', 'REVIEWER-DEV-PLAN-FREEZE.json',
        'capture-plan.json', 'HOST-REPORT.json', 'RUN.json', 'capture-host', 'capture.cpp', 'physical_controls.hpp'))
    for group in groups:
        paths.extend(Path(group[key]) for key in ('input', 'input_raw'))
        for entry in group['entries']:
            paths.extend(Path(entry[key]) for key in ('reference', 'reference_npy'))
    pins = {str(path): sha(path) for path in paths}
    for path, digest in baseline['source_pins'].items():
        assert sha(path) == digest
        pins[path] = digest
    assert sha(W / 'libcurrent-main.dylib') == baseline['library_sha256']
    dump(R / 'PLAN-FREEZE.json', dict(complete=True, worker='W088', experiment_count=1,
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        hypothesis='Installed IDX LIVE Speed is continuous on the measured steps versus nearest physical 1ms or 0.1ms plateaus.',
        primary_question='Literal same-input/all-other-control-equal reference differences; plateau versus resolved step dependence only.',
        model_classes=dict(nearest_1ms='floor(public_inverse_speed+.5)',
            nearest_0p1ms='.1*floor(public_inverse_speed/.1+.5)',
            continuous_control='Each selected pair has a resolved waveform difference; no unique algorithm or mathematical continuity inferred.'),
        pair_selection=dict(same_integer=SAME_INTEGER, same_tenth=SAME_TENTH),
        windows='Original full/cold200/cold500/firstburst/last3periods plus explicit leading20ms zero-prefix; stereo/MID/SIDE all retained.',
        coverage=dict(families=2, cases=26, pairs=18, windows_per_pair=6, quantities=3, records=324),
        numerical_budget='Per stereo channel e=32*2^-24*(abs(yA)+abs(yB))+1e-12. MID/SIDE bound=(eL+eR)/2. No fitted gain/time/phase/alignment or omitted samples.',
        plateau='All full stereo samples have abs(yA-yB)<=budget; exact uint32 equality is reported separately.',
        resolved='Original first_burst40ms stereo RMS(max(abs(yA-yB)-budget,0))>1e-8 AND peak excess>1e-7 AND >0.1percent channel samples above budget.',
        classification='Each family independently: 1ms-compatible iff all6 same_integer plateau AND all3 same_tenth resolved; 0.1ms-compatible iff all3 same_tenth plateau AND all6 same_integer resolved; continuous-step-dependence iff all9 resolved. Otherwise unresolved. Two valid families agreeing corroborate; no forced selection or output-driven fallback.',
        guards='Each family: component exactly IDX LIVE Intelligent Dynamics Stereo; all metadata/API0 exact; raw/npy archive parity; all frames finite with abs(output)<.9; input and each output first abs>1e-12 at exact original input onset; all pairs zero-prefix within budget. Guard failures retain all scalar records and make that family unresolved.',
        strict_guard='Report every full/named RR AND peak<=1e-4 alongside zero/undefined flags; no model promotion or gate waiver. Classifier uses the frozen absolute numerical budget, not strict null as identity.',
        engineering='Before reference samples: current continuous core, nearest1ms proxy and nearest0.1ms proxy, each fresh core/stream/raw128/ScopedDenormalsOff at actual exposed controls; must classify correctly on the same pairs. Proxies substitute only Speed. No source patch.',
        cached_preexisting_prior='Original preparation already records integer-like behavior and original Soft clipped-state-confound warning. This is a new scoped audit of seen cached Live data, not independent fresh acceptance. E086 analytic fractional Speed remains rejected on heldout; no transplant.',
        setup_notes=['Initial search expected lane-local prepare.py; actual shared source is reference-lane/prepare_development.py. No scientific outputs were decoded during that search.'],
        new_reference_rule='If cached audit is decisive with a valid family, no new reference calls. Otherwise prepare separate prospective root-only 8stream proposal before any outputs; no automatic retry or model changes.',
        no_candidate_patch=True, worker_vendor_loads=0, saved_candidate_audio=0,
        API_latency_is_distinct_from_causal_envelope_phase=True, no_audio_FIFO=True, pins=pins))
    print('FROZEN', sha(R / 'PLAN-FREEZE.json'), flush=True)


def paths(y):
    a = np.asarray(y, np.float64)
    return dict(stereo=a, MID=(a[:, 0] + a[:, 1]) * .5, SIDE=(a[:, 0] - a[:, 1]) * .5)


def difference(a, b, windows):
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    bounds = 32 * 2.**-24 * (abs(a) + abs(b)) + 1e-12
    result = []
    pa, pb = paths(a), paths(b)
    budgets = dict(stereo=bounds, MID=np.mean(bounds, axis=1), SIDE=np.mean(bounds, axis=1))
    for label, (start, end) in windows.items():
        for quantity in ('stereo', 'MID', 'SIDE'):
            left, right, budget = pa[quantity][start:end], pb[quantity][start:end], budgets[quantity][start:end]
            error = left - right
            excess = np.maximum(abs(error) - budget, 0.)
            norm = float(np.linalg.norm(right))
            rr = float(np.linalg.norm(error)) / max(norm, 1e-20)
            peak = float(np.max(abs(error)))
            above = int(np.count_nonzero(excess))
            result.append(dict(label=label, bounds=[start, end], quantity=quantity,
                absolute_rms=float(np.sqrt(np.mean(error * error))), relative_rms=rr, peak_error=peak,
                reference_rms=float(np.sqrt(np.mean(right * right))), reference_zero_energy=norm == 0.,
                relative_rms_defined=norm > 0., denominator_floored=norm < 1e-20,
                strict=rr <= 1e-4 and peak <= 1e-4, above_budget_channel_samples=above,
                total_channel_samples=int(error.size), above_budget_fraction=above / error.size,
                excess_rms=float(np.sqrt(np.mean(excess * excess))), excess_peak=float(np.max(excess)),
                maximum_numerical_budget=float(np.max(budget))))
    full = next(v for v in result if v['label'] == 'full' and v['quantity'] == 'stereo')
    active = next(v for v in result if v['label'] == 'first_burst40ms' and v['quantity'] == 'stereo')
    return dict(plateau=full['above_budget_channel_samples'] == 0,
        resolved=active['excess_rms'] > 1e-8 and active['excess_peak'] > 1e-7 and active['above_budget_fraction'] > .001,
        uint32_equal=bool(np.array_equal(a.astype(np.float32).view(np.uint32), b.astype(np.float32).view(np.uint32))),
        records=result)


def onset(y):
    indices = np.flatnonzero(np.any(abs(y) > 1e-12, axis=1))
    return int(indices[0]) if len(indices) else None


def waveform_guard(y, group):
    return dict(finite=bool(np.isfinite(y).all()), peak=float(np.max(abs(y))),
        headroom=bool(np.max(abs(y)) < .9), first_signal_onset=onset(y),
        onset_matches_input=onset(y) == group['expected_input_onset'],
        clipped_channel_samples={str(t): int(np.count_nonzero(abs(y) >= t)) for t in (.9, .989999, .99)})


def classify(rows, guards):
    same_integer = [v for v in rows if v['kind'] == 'same_integer']
    same_tenth = [v for v in rows if v['kind'] == 'same_tenth']
    assert len(same_integer) == 6 and len(same_tenth) == 3
    prefix_pass = all(next(v for v in row['records'] if v['label'] == 'zero_prefix' and v['quantity'] == 'stereo')['above_budget_channel_samples'] == 0 for row in rows)
    guard_pass = prefix_pass and all(v['finite'] and v['headroom'] and v['onset_matches_input'] for v in guards.values())
    rounded1 = all(v['plateau'] for v in same_integer) and all(v['resolved'] for v in same_tenth)
    rounded01 = all(v['plateau'] for v in same_tenth) and all(v['resolved'] for v in same_integer)
    continuous = all(v['resolved'] for v in rows)
    status = ('COMPATIBLE_WITH_NEAREST_1MS_PLATEAUS' if rounded1 else
        'COMPATIBLE_WITH_NEAREST_0P1MS_PLATEAUS' if rounded01 else
        'RESOLVED_CONTINUOUS_STEP_DEPENDENCE' if continuous else 'UNRESOLVED_PATTERN')
    return dict(status=status if guard_pass else 'UNRESOLVED_GUARD_FAILURE',
        raw_pattern=status, all_guards_pass=guard_pass, zero_prefix_pass=prefix_pass,
        same_integer_plateaus=sum(v['plateau'] for v in same_integer),
        same_integer_resolved=sum(v['resolved'] for v in same_integer),
        same_tenth_plateaus=sum(v['plateau'] for v in same_tenth),
        same_tenth_resolved=sum(v['resolved'] for v in same_tenth))


def render(Core, group, entry, mode):
    x = np.load(group['input'], allow_pickle=False)
    controls = dict(entry['actual_controls'])
    if mode != 'continuous':
        controls['speed'] = quantize(entry['public_inverse_speed'], 1. if mode == 'nearest_1ms' else .1)
    pieces = []
    with Core(W / 'libcurrent-main.dylib', group['rate']) as core:
        assert core.latency == 0
        for start in range(0, len(x), 128):
            pieces.append(core.process(x[start:start + 128], controls))
        assert core.latency == 0
    return np.concatenate(pieces)


def engineering():
    verify()
    assert shutil.disk_usage(R).free >= 4 * 1024**3
    host = module(CORE_HOST, '_w088_core_host')
    scope = module(M / 'parallel20d/independent-denormal-review/scoped_core.py', '_w088_scope')
    Core = scope.make_scoped_core(host.Core, M / 'parallel20d/independent-denormal-review/libfpcr_scope.dylib')
    results = {}
    expected = dict(continuous='RESOLVED_CONTINUOUS_STEP_DEPENDENCE',
        nearest_1ms='COMPATIBLE_WITH_NEAREST_1MS_PLATEAUS', nearest_0p1ms='COMPATIBLE_WITH_NEAREST_0P1MS_PLATEAUS')
    for group in read(R / 'METADATA-PREFLIGHT.json')['groups']:
        entries = {v['name']: v for v in group['entries']}
        for mode in expected:
            rows, guards = [], {}
            for pair in group['pairs']:
                # Pairwise buffers only, discarded before advancing to the next pair.
                a = render(Core, group, entries[pair['left']], mode)
                b = render(Core, group, entries[pair['right']], mode)
                guards[pair['left']] = waveform_guard(a, group)
                guards[pair['right']] = waveform_guard(b, group)
                rows.append(pair | difference(a, b, group['windows']))
                del a, b
            decision = classify(rows, guards)
            results[group['family'] + '/' + mode] = dict(decision=decision, guards=guards, pairs=rows,
                matches_expected=decision['status'] == expected[mode])
            print('ENGINEERING', group['family'], mode, decision['status'], flush=True)
    all_pass = all(v['matches_expected'] for v in results.values())
    verify()
    dump(R / 'ENGINEERING.json', dict(complete=True, all_pass=all_pass, classifiers=results,
        actual_core_streams=108, cached_reference_samples_read=0, vendor_loads=0,
        saved_candidate_audio=0, raw128=True, ScopedDenormalsOff=True, API0=True,
        plan_sha256=sha(R / 'PLAN-FREEZE.json')))


def analyze():
    verify()
    assert read(R / 'ENGINEERING.json')['all_pass']
    results = {}
    for group in read(R / 'METADATA-PREFLIGHT.json')['groups']:
        entries = {v['name']: v for v in group['entries']}
        guards, rows = {}, []
        for entry in group['entries']:
            y = np.fromfile(entry['reference'], np.float32).reshape(group['frames'], 2)
            archived = np.load(entry['reference_npy'], allow_pickle=False)
            assert np.array_equal(y.view(np.uint32), archived.view(np.uint32))
            guards[entry['name']] = waveform_guard(y, group) | dict(raw_npy_uint32_equal=True)
            del y, archived
        for pair in group['pairs']:
            a = np.fromfile(entries[pair['left']]['reference'], np.float32).reshape(group['frames'], 2)
            b = np.fromfile(entries[pair['right']]['reference'], np.float32).reshape(group['frames'], 2)
            rows.append(pair | difference(a, b, group['windows']))
            del a, b
        results[group['family']] = dict(decision=classify(rows, guards), guards=guards, pairs=rows)
        print('REFERENCE', group['family'], results[group['family']]['decision']['status'], flush=True)
    valid = [v['decision']['status'] for v in results.values() if v['decision']['all_guards_pass']]
    decisive = bool(valid) and all(v == valid[0] and v != 'UNRESOLVED_PATTERN' for v in valid)
    verdict = valid[0] if decisive else 'UNRESOLVED_CACHED_AUDIT'
    verify()
    dump(R / 'RESULT.json', dict(complete=True, worker='W088', experiment_count=1,
        verdict=verdict, cached_audit_decisive=decisive, valid_families=len(valid), families=results,
        records=324, cached_cases=26, new_vendor_streams=0, worker_vendor_loads=0,
        no_new_reference_required=decisive, cached_seen_development_only=True,
        plan_sha256=sha(R / 'PLAN-FREEZE.json'), engineering_sha256=sha(R / 'ENGINEERING.json'),
        candidate_patch=False, development_eligible=False, production_acceptance=False,
        saved_candidate_audio=0, no_fit_alignment_time_gain_or_FIFO=True,
        limits=['Pairwise Speed effect only; no fitted attack/release law, unique vendor algorithm or mathematical continuity claim.',
            'Two fixed sources/rates/control settings; exact ties and other Speed ranges are untested.',
            'Original E086 heldout rejection remains unchanged; no production or device action.',
            'API0/input-relative onset are separate from causal envelope/filter phase and host roundtrip.']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('freeze', 'engineering', 'analyze'))
    command = parser.parse_args().command
    if command == 'freeze':
        freeze()
    elif command == 'engineering':
        engineering()
    else:
        analyze()
