"""Replay twelve frozen local Live holdouts through actual signed Focus VST3/CAPI.

No reference plugin or audio device is opened. Uses original physical controls,
event frames, partial blocks and reset=False protocol with zero alignment/gain
fit. Writes scalar JSON only; saved audio arrays stay local and unchanged.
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
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write(path, report):
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture-root', type=Path, required=True)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--core-library', type=Path, required=True)
    p.add_argument('--source-root', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--expected-binary-sha256')
    p.add_argument('--expected-core-sha256')
    args = p.parse_args()
    args.controls_helper = args.source_root / 'tools/vst3_controls.py'
    args.core_helper = args.source_root / 'tools/core_host.py'
    args.expected_controls_helper_sha256 = None
    args.expected_core_helper_sha256 = None
    args.prediction_key = 'candidate-v1'
    verifier_path = args.source_root / 'tools/verify_vst3_routing.py'
    verify = load_module(verifier_path, '_live_replay_utils')
    controls = load_module(args.controls_helper, '_live_replay_controls')
    host = load_module(args.core_helper, '_live_replay_core')
    fp, rp = args.capture_root / 'CAPTURE-FREEZE.json', args.capture_root / 'RUN.json'
    freeze, run = json.loads(fp.read_text()), json.loads(rp.read_text())
    require(freeze['complete'] and run['complete'], 'Capture is incomplete')
    require(digest(fp) == run['capture_freeze_sha256'], 'Capture/freeze hash mismatch')
    require(digest(freeze['reviewer_plan']) == freeze['reviewer_plan_sha256'], 'Reviewer plan changed')
    require(len(freeze['cases']) == len(run['cases']) == 12, 'Expected all twelve holdouts')
    for path, pin in freeze['pinned_files'].items():
        require(digest(path) == pin, 'Frozen file changed: ' + path)
    refs = {r['name']: r for r in run['cases']}
    before = verify.snapshot(args)
    report = {'complete': False, 'scope': __doc__, 'verifier_sha256': digest(Path(__file__)),
              'reused_verifier_sha256': digest(verifier_path), 'artifact_snapshot_before': before,
              'capture_freeze_sha256': digest(fp), 'capture_run_sha256': digest(rp),
              'reviewer_plan_sha256': freeze['reviewer_plan_sha256'],
              'gate': {'wrapper_core_relative_rms_and_peak': 1e-5,
                       'final_core_frozen_candidate_relative_rms_and_peak': 1e-5,
                       'reference_strict_relative_rms_and_peak': 1e-4},
              'protocol': {'fresh_plugin_and_core_each_case': True, 'buffer_frames': 128,
                           'reset': False, 'alignment_samples': 0, 'gain_fit': False,
                           'physical_requests_unchanged': True, 'reference_plugin_loaded': False,
                           'audio_arrays_written': False}, 'cases': [], 'failures': []}
    write(args.report, report)
    try:
        for case in freeze['cases']:
            cap = refs[case['name']]
            require(digest(case['input']) == case['input_sha256'], 'Input changed')
            require(digest(cap['reference']) == cap['reference_sha256'], 'Reference changed')
            pred = case['predictions']['candidate-v1']
            require(digest(pred['file']) == pred['sha256'], 'Frozen prediction changed')
            x = np.load(case['input'])
            ref = np.load(cap['reference'])
            frozen = np.load(pred['file'])
            replay_case = dict(case)
            replay_case['predictions'] = {'candidate-v1': {'declared_latency_samples': 0}}
            actual, expected, pre, post, lengths, latencies = verify.render(
                replay_case, x, args, controls, host.Core)
            row = {'name': case['name'], 'rate': case['rate'], 'family': case['family'],
                   'wrapper_core': verify.metrics(actual, expected),
                   'final_core_frozen_candidate': verify.metrics(expected, frozen),
                   'wrapper_reference': verify.metrics(actual, ref),
                   'core_reference': verify.metrics(expected, ref),
                   'readbacks_before': pre, 'readbacks_after': post,
                   'segment_lengths': lengths, 'reported_latencies': latencies,
                   'wrapper_output_sha256': verify.npy_hash(actual),
                   'core_output_sha256': verify.npy_hash(expected),
                   'events': [], 'segments': []}
            for label, mm in [('wrapper_core', row['wrapper_core']),
                              ('final_core_frozen_candidate', row['final_core_frozen_candidate'])]:
                if mm['relative_rms'] > 1e-5 or mm['peak_error'] > 1e-5:
                    report['failures'].append({'case': case['name'], 'kind': label, 'window': 'full', 'metric': mm})
            for phase, backs in [('before', pre), ('after', post)]:
                for i, back in enumerate(backs):
                    if back['issues']:
                        report['failures'].append({'case': case['name'], 'kind': 'parameter_readback',
                                                   'phase': phase, 'segment': i, 'issues': back['issues']})
            if any(v != 0 for v in latencies):
                report['failures'].append({'case': case['name'], 'kind': 'nonzero_latency', 'values': latencies})
            windows = [('segment', a, b) for a, b in zip(case['bounds'], case['bounds'][1:])]
            windows += [('event', a, b) for a, b in case['event_metric_windows_frames']]
            for kind, a, b in windows:
                z = {'bounds': [a, b], 'wrapper_core': verify.metrics(actual[a:b], expected[a:b]),
                     'final_core_frozen_candidate': verify.metrics(expected[a:b], frozen[a:b]),
                     'wrapper_reference': verify.metrics(actual[a:b], ref[a:b])}
                row['segments' if kind == 'segment' else 'events'].append(z)
                for label in ['wrapper_core', 'final_core_frozen_candidate']:
                    mm = z[label]
                    if mm['relative_rms'] > 1e-5 or mm['peak_error'] > 1e-5:
                        report['failures'].append({'case': case['name'], 'kind': label,
                                                   'window': kind, 'bounds': [a, b], 'metric': mm})
            report['cases'].append(row)
            write(args.report, report)
            print(case['name'], 'wrapper/core', row['wrapper_core']['peak_error'],
                  'final/frozen', row['final_core_frozen_candidate']['peak_error'], flush=True)
        after = verify.snapshot(args)
        report['artifact_snapshot_after'] = after
        require(before == after, 'Artifact/source changed during replay')
        for path, pin in freeze['pinned_files'].items():
            require(digest(path) == pin, 'Frozen file changed during replay: ' + path)
        report['complete'] = True
        report['all_wrapper_core_gates_pass'] = not report['failures']
        report['summary'] = {
            'cases': len(report['cases']),
            'segments': sum(len(c['segments']) for c in report['cases']),
            'events': sum(len(c['events']) for c in report['cases']),
            'maximum_wrapper_core_peak_error': max(c['wrapper_core']['peak_error'] for c in report['cases']),
            'maximum_final_core_frozen_peak_error': max(c['final_core_frozen_candidate']['peak_error'] for c in report['cases'])}
        write(args.report, report)
        return 0 if report['all_wrapper_core_gates_pass'] else 1
    except Exception as exc:
        report['exception'] = repr(exc)
        write(args.report, report)
        raise


if __name__ == '__main__':
    raise SystemExit(main())
