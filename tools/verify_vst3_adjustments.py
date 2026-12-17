"""Replay frozen local Live control captures through the signed FOCUS VST3/core.

Retains original physical requests, event frames and reset=False timestamps.
No reference plugin/device is opened and no offset or gain is fitted. Reports
all planned cases/windows, including canonical named/target, cold/late and SIDE/MID probe windows and
incomplete failures. SIDE uses only the original declared impulse amplitude.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WINDOW_CATEGORIES = {
    'segment': 'segments', 'event': 'events', 'cold': 'cold_windows',
    'late': 'late_windows', 'side': 'side_windows', 'probe': 'probe_windows',
    'target': 'target_windows',
}


def declared_windows(case, field, allowed_kinds):
    """Validate named original-frame stereo scopes without translating bounds."""
    collection = case.get(field, [])
    require(isinstance(collection, list), field + ' must be a list')
    windows, labels = [], set()
    for item in collection:
        require(isinstance(item, dict), field + ' entries must be objects')
        kind, label, bounds = item.get('kind'), item.get('label'), item.get('bounds')
        require(isinstance(kind, str) and kind in allowed_kinds,
                field + ' has an invalid kind')
        require(isinstance(label, str) and bool(label.strip()),
                field + ' label must be nonempty')
        require(isinstance(bounds, list) and len(bounds) == 2
                and all(type(v) is int for v in bounds), field + ' has invalid bounds')
        start, end = bounds
        require(0 <= start < end <= case['bounds'][-1], field + ' bounds out of range')
        require((kind, label) not in labels, field + ' has a duplicate named window')
        labels.add((kind, label))
        require('frame' not in item or type(item['frame']) is int and item['frame'] == start,
                field + ' frame must equal the original bounds start')
        require(item.get('quantity', 'stereo') == 'stereo', field + ' quantity must be stereo')
        require('material_guard' not in item or type(item['material_guard']) is bool,
                field + ' material_guard must be boolean')
        windows.append((kind, start, label, bounds))
    return windows


def extra_windows(case):
    """Normalize archived event schemas, cold/late scopes and declared probes."""
    windows = []
    for event in case.get('event_windows', []):
        for label, bounds in event.items():
            if label != 'event_frame':
                windows.append(('event', event['event_frame'], label, bounds))
    for event in case.get('events', []):
        for label, bounds in event.get('windows', {}).items():
            windows.append(('event', event['frame'], label, bounds))
    for start, end in case.get('event_metric_windows_frames', []):
        windows.append(('event', start, 'event', [start, end]))
    for label, bounds in case.get('cold_windows', {}).items():
        windows.append(('cold', bounds[0], label, bounds))
    for index, bounds in enumerate(case.get('late_windows', [])):
        windows.append(('late', bounds[0], f'late{index}', bounds))
    for field in ['side_tail_windows', 'side_target_windows']:
        mapping = case.get(field, {})
        require(isinstance(mapping, dict), 'SIDE window collection must be a mapping')
        for label, bounds in mapping.items():
            require(isinstance(label, str) and label, 'SIDE window label must be nonempty')
            windows.append(('side', 0, field + '.' + label, bounds))
    for field in ['side_tail_window', 'first_side_measurement_window', 'pre_side_zero_window']:
        if field in case:
            windows.append(('side', 0, field, case[field]))
    for field in ['steady_mid_measurement_window', 'pre_side_mid_window']:
        if field in case:
            windows.append(('probe', 0, field, case[field]))
    windows += declared_windows(case, 'target_windows', {'target'})
    return windows


def event_windows(case):
    """Compatibility view of every declared extra window."""
    return [(frame, label, bounds) for _, frame, label, bounds in extra_windows(case)]


def planned_windows(case):
    bounds = case['bounds']
    require(isinstance(bounds, list) and len(bounds) >= 2, 'Missing segment bounds')
    require(isinstance(case['controls'], list) and len(case['controls']) + 1 == len(bounds),
            'Control/segment counts differ')
    require(all(type(v) is int for v in bounds) and bounds[0] == 0
            and all(b > a for a, b in zip(bounds, bounds[1:])), 'Invalid segment bounds')
    if 'frames' in case:
        require(bounds[-1] == case['frames'], 'Bounds/frame count mismatch')
    if 'windows' in case:
        windows = declared_windows(case, 'windows', {'segment', 'event', 'cold', 'late'})
        segments = [window for kind, _, _, window in windows if kind == 'segment']
        require(segments == [[a, b] for a, b in zip(bounds, bounds[1:])],
                'Canonical segment windows must exactly cover the original segment bounds')
    else:
        windows = [('segment', a, 'segment', [a, b]) for a, b in zip(bounds, bounds[1:])]
    windows += extra_windows(case)
    seen, result = set(), []
    for kind, frame, label, window in windows:
        require(isinstance(window, (list, tuple)) and len(window) == 2
                and all(type(v) is int for v in window), 'Invalid window bounds')
        start, end = window
        if kind in ['side', 'probe']:
            frame = start
        require(type(frame) is int and 0 <= frame < bounds[-1]
                and 0 <= start < end <= bounds[-1], 'Out-of-range event/segment window')
        key = (kind, frame, label, start, end)
        require(key not in seen, 'Duplicate window in frozen plan')
        seen.add(key)
        item = {'kind': kind, 'frame': frame, 'label': label,
                'bounds': list(window), 'status': 'pending',
                'quantity': {'side': 'normalized_side', 'probe': 'mid'}.get(kind, 'stereo')}
        for declared in case.get('windows', []) + case.get('target_windows', []):
            if (declared['kind'], declared['label'], declared['bounds']) == (kind, label, list(window)):
                if 'material_guard' in declared:
                    item['material_guard'] = declared['material_guard']
        if kind == 'side':
            amplitude = case.get('side_amplitude')
            require(type(amplitude) in [int, float] and np.isfinite(amplitude)
                    and amplitude > 0, 'SIDE windows require the positive original side_amplitude')
            item['original_side_amplitude'] = amplitude
            item['normalization'] = '(L-R)/(2*original_side_amplitude)'
            if label == 'first_side_measurement_window':
                require(end == start + 1, 'First SIDE measurement must cover exactly one sample')
        result.append(item)
    return result


def window_samples(data, item):
    """Project the original-frame window without any fitted gain or offset."""
    start, end = item['bounds']
    value = data[start:end]
    if item['quantity'] == 'normalized_side':
        return (value[:, 0].astype(np.float64) - value[:, 1].astype(np.float64)) / (
            2. * item['original_side_amplitude'])
    if item['quantity'] == 'mid':
        return .5 * (value[:, 0].astype(np.float64) + value[:, 1].astype(np.float64))
    return value


def validate_original_side_amplitude(case, data):
    """Check a declared first probe against its original input, never output."""
    if 'first_side_measurement_window' not in case:
        return
    frame = case['first_side_measurement_window'][0]
    observed = .5 * (float(data[frame, 0]) - float(data[frame, 1]))
    amplitude = case['side_amplitude']
    tolerance = 4. * np.finfo(np.float32).eps * max(
        1., abs(amplitude), float(np.max(np.abs(data[frame]))))
    require(abs(observed-amplitude) <= tolerance,
            'Declared original SIDE amplitude differs from the first input probe')


def window_metrics(actual, expected, item, verify):
    a, b = window_samples(actual, item), window_samples(expected, item)
    if item['quantity'] == 'stereo':
        return verify.metrics(a, b)
    require(a.shape == b.shape and a.ndim == 1 and len(a) > 0
            and np.isfinite(a).all() and np.isfinite(b).all(), 'Invalid projected probe samples')
    error = a-b
    relative = float(np.linalg.norm(error) / max(float(np.linalg.norm(b)), 1e-20))
    peak = float(np.max(np.abs(error)))
    return {'relative_rms': relative, 'peak_error': peak,
            'strict_identity_gate_pass': relative <= 1e-4 and peak <= 1e-4}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root', type=Path, required=True)
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--core-library', type=Path, required=True)
    p.add_argument('--prediction-key', help='Optional frozen prediction; exact core replay is required')
    p.add_argument('--expected-binary-sha256')
    p.add_argument('--expected-core-sha256')
    p.add_argument('--expected-controls-helper-sha256')
    p.add_argument('--expected-core-helper-sha256')
    p.add_argument('--expected-routing-helper-sha256')
    p.add_argument('--report', type=Path, required=True,
                   help='Fresh JSON output path; must not already exist or be a symlink')
    args = p.parse_args()
    args.source_root = args.source_root.resolve()
    args.controls_helper = args.source_root / 'tools/vst3_controls.py'
    args.core_helper = args.source_root / 'tools/core_host.py'
    routing_path = args.source_root / 'tools/verify_vst3_routing.py'
    self_path = Path(__file__).resolve()
    require(not args.report.exists() and not args.report.is_symlink(),
            'Report path must be fresh: existing files and symlinks are never overwritten')
    protected = [args.plan, args.run, args.core_library, routing_path, self_path,
                 args.controls_helper, args.core_helper]
    require(args.report.resolve() not in {v.resolve() for v in protected}
            and not args.report.resolve().is_relative_to(args.plugin.resolve()),
            'Report would overwrite an input, helper or plugin artifact')
    args.report.parent.mkdir(parents=True, exist_ok=True)
    report = {'complete': False, 'scope': __doc__, 'protocol': {
        'alignment_samples': 0, 'gain_fit': False, 'buffer_frames': 128,
        'reset': False, 'fresh_plugin_and_core_each_case': True,
        'physical_requests_unchanged': True, 'reference_plugin_loaded': False,
        'audio_arrays_written': False}, 'gate': {
        'wrapper_core_relative_rms_and_peak': 1e-5,
        'core_frozen_relative_rms_and_peak': 1e-5,
        'core_frozen_bit_exact_required': bool(args.prediction_key),
        'reference_probe_relative_rms_and_peak_report_only': 1e-4},
        'cases': [], 'failures': [], 'all_wrapper_gates_pass': False,
        'all_required_gates_pass': False, 'phase': 'preflight'}
    file_pins, verifier_before, before, verify = {}, None, None, None
    current = None

    def save():
        args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')

    def pin(path, expected=None):
        path = Path(path).resolve()
        value = digest(path)
        require(expected is None or value == expected, 'File hash mismatch: ' + str(path))
        require(str(path) not in file_pins or file_pins[str(path)] == value,
                'File changed during preflight: ' + str(path))
        file_pins[str(path)] = value
        return value

    def read_pinned(path):
        # Hash the same bytes that are parsed; the final pin check detects any
        # concurrent change after this read.
        path = Path(path).resolve()
        data = path.read_bytes()
        value = hashlib.sha256(data).hexdigest()
        require(str(path) not in file_pins or file_pins[str(path)] == value,
                'JSON changed during preflight: ' + str(path))
        file_pins[str(path)] = value
        return json.loads(data), value

    def gate(name, label, metrics):
        if metrics['relative_rms'] > 1e-5 or metrics['peak_error'] > 1e-5:
            report['failures'].append({'case': name, 'window': label, 'metrics': metrics})

    save()
    try:
        verifier_before = {'self': pin(self_path),
                           'routing_helper': pin(routing_path, args.expected_routing_helper_sha256)}
        report['verifier_sha256'] = verifier_before['self']
        report['verifier_files_sha256_before'] = verifier_before
        verify = load_module(routing_path, '_focus_adjustment_render')
        controls = load_module(args.controls_helper, '_focus_adjustment_controls')
        host = load_module(args.core_helper, '_focus_adjustment_core')
        plan, plan_sha = read_pinned(args.plan)
        run, run_sha = read_pinned(args.run)
        report.update({'plan_sha256': plan_sha, 'run_sha256': run_sha,
                       'prediction_key': args.prediction_key})
        require(plan['complete'] and run['complete'], 'Incomplete plan/capture')
        links = [run[k] for k in ['reviewer_plan_sha256', 'capture_freeze_sha256'] if k in run]
        require(links and plan_sha in links, 'Plan/capture hash mismatch or missing provenance')
        if 'capture_freeze_sha256' in run:
            freeze_path = args.run.parent / 'CAPTURE-FREEZE.json'
            pin(freeze_path, run['capture_freeze_sha256'])
            report['capture_freeze_sha256'] = run['capture_freeze_sha256']
        if 'host_report_sha256' in run:
            pin(args.run.parent / 'HOST-REPORT.json', run['host_report_sha256'])
            report['host_report_sha256'] = run['host_report_sha256']
        names = [c['name'] for c in plan['cases']]
        run_names = [c['name'] for c in run['cases']]
        require(names and len(set(names)) == len(names) and len(set(run_names)) == len(run_names)
                and len(names) == len(run_names) and set(names) == set(run_names),
                'Empty, duplicate or mismatched case sets')
        references = {case['name']: case for case in run['cases']}
        for case in plan['cases']:
            windows = planned_windows(case)
            row = {'name': case['name'], 'rate': case['rate'], 'status': 'pending',
                   **{category: [] for category in WINDOW_CATEGORIES.values()}}
            for window in windows:
                row[WINDOW_CATEGORIES[window['kind']]].append(window)
            report['cases'].append(row)
        before = verify.snapshot(args)
        report['artifact_snapshot_before'] = before
        save()
        for case, row in zip(plan['cases'], report['cases']):
            current = row
            name = case['name']
            row['status'] = 'running'
            report['phase'] = 'case preflight: ' + name
            reference = references[name]
            pin(case['input'], case['input_sha256'])
            pin(reference['reference'], reference['reference_sha256'])
            require(reference['reported_latency_samples'] == 0, 'Reference has nonzero latency')
            x = np.load(case['input'], allow_pickle=False)
            ref = np.load(reference['reference'], allow_pickle=False)
            require(x.dtype == np.float32 and x.ndim == 2 and x.shape[1] == 2
                    and np.isfinite(x).all() and ref.dtype == np.float32
                    and ref.shape == x.shape and np.isfinite(ref).all(),
                    'Expected matching finite stereo float32 input/reference')
            require(case['bounds'][-1] == len(x), 'Input length differs from frozen bounds')
            validate_original_side_amplitude(case, x)
            for requested in case['controls']:
                require(set(requested) == controls.PARAMETER_KEYS, 'Incomplete physical control state')
                controls.raw_controls(requested)
            replay_case = dict(case)
            replay_case.setdefault('protocol', 'streaming')
            require(not replay_case['protocol'].startswith('one-shot'), 'Raw streaming is required')
            frozen, frozen_key = None, args.prediction_key
            if frozen_key:
                prediction = case['predictions'][frozen_key]
                pin(prediction['file'], prediction['sha256'])
                frozen = np.load(prediction['file'], allow_pickle=False)
                require(frozen.dtype == np.float32 and frozen.shape == x.shape
                        and np.isfinite(frozen).all(), 'Invalid frozen prediction')
            # The shared renderer checks the exact declared zero-latency protocol.
            render_args = argparse.Namespace(**vars(args))
            render_args.prediction_key = 'zero-latency-adjustment-replay'
            replay_case['predictions'] = {render_args.prediction_key: {'declared_latency_samples': 0}}
            report['phase'] = 'render: ' + name
            actual, expected, pre, post, lengths, latencies = verify.render(
                replay_case, x, render_args, controls, host.Core)
            row.update({'wrapper_core': verify.metrics(actual, expected),
                        'core_reference': verify.metrics(expected, ref),
                        'wrapper_reference': verify.metrics(actual, ref),
                        'reported_latency_samples': latencies, 'controls_before': pre,
                        'controls_after': post, 'segment_lengths': lengths,
                        'wrapper_output_sha256': verify.npy_hash(actual),
                        'core_output_sha256': verify.npy_hash(expected)})
            gate(name, 'full wrapper/core', row['wrapper_core'])
            for phase, records in [('before', pre), ('after', post)]:
                for index, record in enumerate(records):
                    if record['issues']:
                        report['failures'].append({'case': name, 'phase': phase, 'segment': index,
                                                   'readback_issues': record['issues']})
            if any(value != 0 for value in latencies):
                report['failures'].append({'case': name, 'kind': 'nonzero_latency', 'values': latencies})
            if frozen is not None:
                row['core_frozen_candidate'] = verify.metrics(expected, frozen)
                row['core_frozen_candidate_bit_exact'] = bool(np.array_equal(expected, frozen))
                gate(name, 'full core/frozen', row['core_frozen_candidate'])
                if not row['core_frozen_candidate_bit_exact']:
                    report['failures'].append({'case': name, 'kind': 'core_frozen_not_bit_exact'})
            for category in WINDOW_CATEGORIES.values():
                for item in row[category]:
                    start, end = item['bounds']
                    item.update({'wrapper_core': window_metrics(actual, expected, item, verify),
                                 'core_reference': window_metrics(expected, ref, item, verify),
                                 'wrapper_reference': window_metrics(actual, ref, item, verify)})
                    gate(name, f'{category} {item["frame"]} {item["label"]}', item['wrapper_core'])
                    if frozen is not None:
                        item['core_frozen_candidate'] = window_metrics(expected, frozen, item, verify)
                        gate(name, f'{category} {item["frame"]} {item["label"]} core/frozen', item['core_frozen_candidate'])
                    if item['quantity'] == 'normalized_side':
                        item['normalized_side_first_sample'] = {
                            'wrapper': float(window_samples(actual, item)[0]),
                            'core': float(window_samples(expected, item)[0]),
                            'reference': float(window_samples(ref, item)[0])}
                    item['status'] = 'complete'
            row['status'] = 'complete'
            save()
            print(name, 'wrapper/core peak', row['wrapper_core']['peak_error'], flush=True)
        report['complete'] = True
        report['phase'] = 'finished'
    except Exception as exc:
        report['exception'] = type(exc).__name__ + ': ' + str(exc)
        report['failures'].append({'case': current['name'] if current else None,
                                   'kind': 'exception', 'phase': report['phase'],
                                   'exception': report['exception']})
        if current is not None:
            current['status'] = 'error'
            current['exception'] = report['exception']
    finally:
        try:
            after = verify.snapshot(args) if verify is not None else None
            report['artifact_snapshot_after'] = after
            report['artifacts_sources_and_signature_unchanged'] = before is not None and before == after
        except Exception as exc:
            report['artifact_snapshot_after_error'] = type(exc).__name__ + ': ' + str(exc)
            report['artifacts_sources_and_signature_unchanged'] = False
        changed = []
        for path, expected in file_pins.items():
            try:
                if digest(path) != expected:
                    changed.append(path)
            except OSError:
                changed.append(path)
        report['pinned_files_sha256'] = file_pins
        report['changed_or_missing_pinned_files'] = changed
        report['all_plan_run_helpers_and_data_pins_unchanged'] = not changed
        try:
            verifier_after = {'self': digest(self_path), 'routing_helper': digest(routing_path)}
            report['verifier_files_sha256_after'] = verifier_after
            report['verifier_files_unchanged'] = verifier_before is not None and verifier_before == verifier_after
        except OSError as exc:
            report['verifier_files_after_error'] = repr(exc)
            report['verifier_files_unchanged'] = False
        full_metrics = [c['wrapper_core'] for c in report['cases'] if 'wrapper_core' in c]
        count = lambda category, status=None: sum(
            1 for case in report['cases'] for item in case[category]
            if status is None or item['status'] == status)
        categories = WINDOW_CATEGORIES.values()
        planned = {key: count(key) for key in categories}
        completed = {key: count(key, 'complete') for key in categories}
        report['summary'] = {'planned_cases': len(report['cases']),
            'completed_cases': sum(c['status'] == 'complete' for c in report['cases']),
            'planned_windows': planned, 'completed_windows': completed,
            'missing_window_count': sum(planned.values()) - sum(completed.values()),
            'maximum_wrapper_core_peak_error': max((m['peak_error'] for m in full_metrics), default=None),
            'zero_reported_latency': bool(report['cases']) and all(
                c['status'] == 'complete' and not any(c['reported_latency_samples']) for c in report['cases']),
            'completed_side_reference_strict_windows': {key: sum(
                item['status'] == 'complete' and item.get(key, {}).get('strict_identity_gate_pass') is True
                for case in report['cases'] for item in case['side_windows'])
                for key in ['wrapper_reference', 'core_reference']}}
        report['summary']['completed_reference_strict_windows'] = {
            category: {key: sum(
                item['status'] == 'complete' and item.get(key, {}).get('strict_identity_gate_pass') is True
                for case in report['cases'] for item in case[category])
                for key in ['wrapper_reference', 'core_reference']}
            for category in categories}
        # Reference identity remains report-only. Preserve every category in
        # the format-parity strict-pass inventory for external frozen gates.
        report['summary']['reference_strict_preservation'] = {
            category: {
                'core_strict_passes': sum(
                    item['status'] == 'complete'
                    and item.get('core_reference', {}).get('strict_identity_gate_pass') is True
                    for case in report['cases'] for item in case[category]),
                'core_passes_preserved_by_wrapper': sum(
                    item['status'] == 'complete'
                    and item.get('core_reference', {}).get('strict_identity_gate_pass') is True
                    and item.get('wrapper_reference', {}).get('strict_identity_gate_pass') is True
                    for case in report['cases'] for item in case[category]),
            } for category in categories}
        invariants = [report['artifacts_sources_and_signature_unchanged'],
                      report['all_plan_run_helpers_and_data_pins_unchanged'], report['verifier_files_unchanged']]
        if not all(invariants):
            report['failures'].append({'kind': 'artifact_or_pin_verification_failed'})
        all_cases = bool(report['cases']) and all(c['status'] == 'complete' for c in report['cases'])
        passed = report['complete'] and all_cases and not report['summary']['missing_window_count'] and not report['failures']
        report['all_wrapper_gates_pass'] = bool(passed)
        report['all_required_gates_pass'] = bool(passed)
        save()
    return 0 if report['all_required_gates_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
