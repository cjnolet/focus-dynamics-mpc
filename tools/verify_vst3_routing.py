"""Replay eight local frozen routing holdouts through signed Focus VST3/CAPI.

No reference plugin is loaded. This writes only the requested scalar JSON
report; all saved input/reference/prediction arrays remain in their local root.
One-shot cases retain host latency compensation, while streaming cases retain
the exact reset=False event/partial-buffer protocol. There is no timing/gain fit.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import hashlib
import importlib.util
import io
import json
import platform
import subprocess
from pathlib import Path

import numpy as np
from pedalboard import load_plugin


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_helper(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def snapshot(args):
    require(platform.system() == 'Darwin', 'This signed-bundle verifier requires macOS')
    binaries = [p for p in (args.plugin / 'Contents/MacOS').iterdir() if p.is_file()]
    require(len(binaries) == 1, 'Expected one actual VST3 Mach-O executable')
    hashes = {
        'plugin_binary': digest(binaries[0]), 'core_library': digest(args.core_library),
        'controls_helper': digest(args.controls_helper), 'core_helper': digest(args.core_helper),
    }
    pins = {'plugin_binary': args.expected_binary_sha256,
            'core_library': args.expected_core_sha256,
            'controls_helper': args.expected_controls_helper_sha256,
            'core_helper': args.expected_core_helper_sha256}
    for key, expected in pins.items():
        if expected is not None:
            require(hashes[key] == expected, f'{key} hash differs from its explicit expected hash')
    verified = subprocess.run(['codesign', '--verify', '--deep', '--strict', '--verbose=2', str(args.plugin)],
                              capture_output=True, text=True)
    require(verified.returncode == 0, 'Actual VST3 signature validation failed: ' + verified.stderr)
    described = subprocess.run(['codesign', '--display', '--verbose=4', str(args.plugin)],
                               capture_output=True, text=True)
    require(described.returncode == 0, 'Cannot inspect actual VST3 signature')
    signature = {}
    for line in (described.stdout + described.stderr).splitlines():
        for key in ['Identifier', 'Signature', 'CDHash', 'CandidateCDHashFull sha256', 'TeamIdentifier']:
            if line.startswith(key + '='):
                signature[key] = line.split('=', 1)[1]
    require(signature.get('Identifier') == 'audio.freqheads.focusdynamics', 'Unexpected code identifier')
    bundle = {str(p.relative_to(args.plugin)): digest(p) for p in sorted(args.plugin.rglob('*')) if p.is_file()}
    source_paths = sorted((args.source_root / 'include/focus').glob('*.hpp'))
    require(source_paths, 'No DSP headers found under --source-root')
    for relative in ['CMakeLists.txt', 'plugin/processor.cpp', 'tools/core_stream.cpp',
                     'tools/core_host.py', 'tools/vst3_controls.py']:
        path = args.source_root / relative
        if path.is_file():
            source_paths.append(path)
    sources = {str(p.relative_to(args.source_root)): digest(p) for p in source_paths}
    return {'hashes': hashes, 'bundle_files_sha256': bundle,
            'source_files_sha256': sources, 'signature': signature,
            'codesign_verify_deep_strict_pass': True}


def npy_hash(array):
    encoded = io.BytesIO()
    # A wrapper transpose may be Fortran contiguous. Canonicalize layout so
    # hashes describe identical samples rather than .npy order-header choices.
    np.save(encoded, np.ascontiguousarray(array))
    return hashlib.sha256(encoded.getvalue()).hexdigest()


def metrics(actual, expected):
    require(actual.shape == expected.shape and actual.ndim == 2 and actual.shape[1] == 2,
            'Output shape does not match the exact captured protocol')
    require(np.isfinite(actual).all() and np.isfinite(expected).all(), 'Non-finite output')
    error = actual.astype(np.float64) - expected.astype(np.float64)
    denominator = float(np.linalg.norm(expected.astype(np.float64)))
    relative = float(np.linalg.norm(error) / max(denominator, 1e-20))
    peak = float(np.max(np.abs(error)))
    return {'relative_rms': relative, 'peak_error': peak,
            'strict_identity_gate_pass': relative <= 1e-4 and peak <= 1e-4}


def archived_metrics(actual, reference):
    # Preserve the archived denominator precision when auditing frozen scalars.
    error = actual.astype(np.float64) - reference.astype(np.float64)
    return {'relative_rms': float(np.linalg.norm(error) / np.linalg.norm(reference)),
            'peak_error': float(np.max(np.abs(error)))}


def readback_only(plugin, controls, helper):
    requested = helper.raw_controls(controls)
    displayed, actual_raw, issues = {}, {}, []
    for key, value in controls.items():
        raw = float(plugin.parameters[key].raw_value)
        actual_raw[key] = raw
        if abs(raw - requested[key]) > 1e-6:
            issues.append({'parameter': key, 'kind': 'normalized_roundtrip',
                           'requested': requested[key], 'actual': raw, 'tolerance': 1e-6})
        actual = getattr(plugin, key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            tolerance = .051 if key == 'threshold' else .050001
            if abs(float(actual) - float(value)) > tolerance:
                issues.append({'parameter': key, 'kind': 'display_rounding',
                               'requested': value, 'actual': float(actual), 'tolerance': tolerance})
            actual = float(actual)
        else:
            if actual != value:
                issues.append({'parameter': key, 'kind': 'enum_display',
                               'requested': value, 'actual': str(actual)})
            actual = bool(actual) if isinstance(value, bool) else str(actual)
        displayed[key] = actual
    return {'displayed': displayed, 'requested_raw': requested, 'actual_raw': actual_raw, 'issues': issues}


def render(case, x, args, controls_helper, Core):
    plugin = load_plugin(str(args.plugin.resolve()))
    before_readbacks, after_readbacks, lengths, latencies = [], [], [], []
    wrapper_parts, core_parts = [], []
    bounds, controls = case['bounds'], case['controls']
    require(len(bounds) == len(controls) + 1 and bounds[0] == 0 and bounds[-1] == len(x), 'Invalid frozen bounds')
    require(all(b > a for a, b in zip(bounds, bounds[1:])), 'Non-increasing frozen event bounds')
    one_shot = case['protocol'].startswith('one-shot')
    with Core(args.core_library, case['rate']) as core:
        require(core.latency == case['predictions'][args.prediction_key]['declared_latency_samples'],
                'Final core declared latency differs from the frozen protocol')
        if one_shot:
            require(len(controls) == 1, 'One-shot case has multiple controls')
            before_readbacks.append(controls_helper.set_controls_precisely(plugin, controls[0]))
            actual = plugin(x.T, case['rate'], buffer_size=128, reset=True).T.astype(np.float32)
            after_readbacks.append(readback_only(plugin, controls[0], controls_helper))
            lengths.append(len(actual));latencies.append(int(plugin.reported_latency_samples))
            wrapper_parts.append(actual)
            work = np.pad(x, ((0, core.latency), (0, 0)))
            for i in range(0, len(work), 128):
                core_parts.append(core.process(work[i:i + 128], controls[0]))
            expected = np.concatenate(core_parts)[core.latency:core.latency + len(x)]
        else:
            require(bounds[1] >= 128, 'First captured segment must establish buffer size128')
            for a, b, requested in zip(bounds, bounds[1:], controls):
                before_readbacks.append(controls_helper.set_controls_precisely(plugin, requested))
                # Every stream starts reset=False. Do not flush latency, insert
                # pre-roll or change the captured event/partial-block boundaries.
                actual = plugin(x[a:b].T, case['rate'], buffer_size=128, reset=False).T.astype(np.float32)
                after_readbacks.append(readback_only(plugin, requested, controls_helper))
                require(actual.shape == (b - a, 2), 'VST3 changed a captured streaming segment length')
                wrapper_parts.append(actual);lengths.append(len(actual))
                latencies.append(int(plugin.reported_latency_samples))
                for i in range(a, b, 128):
                    # Requested physical controls are passed unchanged. Getter
                    # rounding is recorded only; it never changes core requests.
                    core_parts.append(core.process(x[i:min(i + 128, b)], requested))
            expected = np.concatenate(core_parts)
        actual = np.concatenate(wrapper_parts)
        require(actual.shape == x.shape and expected.shape == x.shape, 'Invalid full output length')
        require(all(v == core.latency for v in latencies), 'VST3/core declared latency mismatch')
        return actual, expected, before_readbacks, after_readbacks, lengths, latencies


def write_report(path, report):
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture-root', '--holdout-root', dest='capture_root', type=Path, required=True,
                        help='Local directory containing frozen-predictions.json, reference-manifest.json and external arrays')
    parser.add_argument('--plugin', type=Path, required=True, help='Actual signed Focus VST3 bundle')
    parser.add_argument('--core-library', '--library', dest='core_library', type=Path, required=True,
                        help='Final CAPI shared library exposing focus_core_*')
    parser.add_argument('--source-root', type=Path, required=True,
                        help='Focus checkout; DSP/wrapper/helper hashes are checked before and after')
    parser.add_argument('--controls-helper', type=Path,
                        help='Public precise setter module; defaults to SOURCE_ROOT/tools/vst3_controls.py')
    parser.add_argument('--core-helper', type=Path,
                        help='CAPI host module; defaults to SOURCE_ROOT/tools/core_host.py')
    parser.add_argument('--prediction-key', default='routing-blockend-fast', help='Candidate prediction/source key in the frozen manifest')
    parser.add_argument('--expected-binary-sha256', help='Optional exact VST3 executable hash pin')
    parser.add_argument('--expected-core-sha256', help='Optional exact CAPI library hash pin')
    parser.add_argument('--expected-controls-helper-sha256', help='Optional exact public setter hash pin')
    parser.add_argument('--expected-core-helper-sha256', help='Optional exact CAPI host helper hash pin')
    parser.add_argument('--expected-frozen-manifest-sha256', help='Optional frozen hypothesis manifest hash pin')
    parser.add_argument('--expected-reference-manifest-sha256', help='Optional saved reference manifest hash pin')
    parser.add_argument('--report', type=Path, required=True, help='Scalar JSON report output; no audio arrays are written')
    args = parser.parse_args()
    args.source_root = args.source_root.resolve()
    args.controls_helper = args.controls_helper or args.source_root / 'tools/vst3_controls.py'
    args.core_helper = args.core_helper or args.source_root / 'tools/core_host.py'
    require(args.report.parent.is_dir(), '--report parent directory must already exist')
    frozen_hash = digest(args.capture_root / 'frozen-predictions.json')
    reference_hash = digest(args.capture_root / 'reference-manifest.json')
    if args.expected_frozen_manifest_sha256 is not None:
        require(frozen_hash == args.expected_frozen_manifest_sha256, 'Frozen hypothesis hash mismatch')
    if args.expected_reference_manifest_sha256 is not None:
        require(reference_hash == args.expected_reference_manifest_sha256, 'Reference manifest hash mismatch')
    frozen = read_json(args.capture_root / 'frozen-predictions.json')
    reference_manifest = read_json(args.capture_root / 'reference-manifest.json')
    require(frozen['complete'] and reference_manifest['complete'], 'Incomplete capture/freeze')
    require(reference_manifest['frozen_predictions_sha256'] == frozen_hash, 'Reference/freeze provenance mismatch')
    require(len(frozen['cases']) == len(reference_manifest['cases']) == 8, 'Expected all eight frozen holdouts')
    for name, expected in frozen['source_hashes'][args.prediction_key].items():
        require(digest(args.source_root / 'include/focus' / name) == expected,
                'Source header differs from the frozen candidate: ' + name)
    before = snapshot(args)
    controls_helper = load_helper(args.controls_helper, '_review_precise_controls')
    core_helper = load_helper(args.core_helper, '_review_core_host')
    report = {'complete': False, 'scope': __doc__, 'verifier_sha256': digest(Path(__file__)),
              'artifact_snapshot_before': before, 'frozen_manifest_sha256': frozen_hash,
              'reference_manifest_sha256': reference_hash,
              'prediction_key': args.prediction_key,
              'versions': {'python': platform.python_version(), 'numpy': np.__version__},
              'gate': {'wrapper_core_maximum_relative_rms': 1e-5, 'wrapper_core_maximum_peak_error': 1e-5,
                       'strict_idx_identity_relative_rms_and_peak': 1e-4},
              'protocol': {'buffer_size': 128, 'fresh_plugin_and_core_per_case': True,
                           'one_shot': 'VST3 resetTrue, host latency compensated; core pads/trims only its declared latency',
                           'streaming': 'VST3 resetFalse on every call; raw retained latency, captured event bounds/partial blocks',
                           'requested_controls_unchanged_in_core': True, 'readbacks_never_replace_requests': True,
                           'alignment_or_gain_fitting': False, 'new_idx_reference_queries': False,
                           'reference_arrays_written_or_published': False},
              'cases': []}
    write_report(args.report, report)
    try:
        for case, cap in zip(frozen['cases'], reference_manifest['cases']):
            require(case['name'] == cap['name'], 'Capture/freeze case order mismatch')
            pred = case['predictions'][args.prediction_key]
            for filename, expected_hash in [(case['input'], case['input_sha256']),
                                            (cap['reference'], cap['reference_sha256']),
                                            (pred['file'], pred['sha256'])]:
                require(digest(args.capture_root / filename) == expected_hash, 'Local array hash changed: ' + filename)
            x = np.load(args.capture_root / case['input'], allow_pickle=False)
            reference = np.load(args.capture_root / cap['reference'], allow_pickle=False)
            prediction = np.load(args.capture_root / pred['file'], allow_pickle=False)
            require(x.dtype == np.float32 and x.ndim == 2 and x.shape[1] == 2 and np.isfinite(x).all(), 'Expected finite stereo float32 input')
            actual, core, assigned, read_after, lengths, latencies = render(case, x, args, controls_helper, core_helper.Core)
            require(all(v == cap['reported_latency_samples'] for v in latencies), 'VST3/reference declared latency mismatch')
            core_hash, wrapper_hash = npy_hash(core), npy_hash(actual)
            core_exact = np.array_equal(core, prediction) and core_hash == pred['sha256']
            require(core_exact, 'Final CAPI does not reproduce frozen candidate: ' + case['name'])
            value = metrics(actual, core)
            start = 0 if case['protocol'].startswith('one-shot') else case['bounds'][1]
            readback_gate = not any(v['issues'] for v in assigned + read_after)
            row = {'name': case['name'], 'sample_rate': case['rate'], 'frames': len(x), 'protocol': case['protocol'],
                   'bounds': case['bounds'], 'requested_controls': case['controls'], 'buffer_size': 128,
                   'wrapper_readbacks_before_processing': assigned, 'wrapper_readbacks_after_processing': read_after,
                   'captured_reference_readbacks': cap['readbacks'], 'output_segment_lengths': lengths,
                   'declared_latency_readbacks': latencies, 'reference_declared_latency': cap['reported_latency_samples'],
                   'hashes': {'input': case['input_sha256'], 'reference': cap['reference_sha256'],
                              'frozen_prediction': pred['sha256'], 'final_core_output_npy': core_hash,
                              'actual_vst3_output_npy': wrapper_hash},
                   'core_bit_identical_to_frozen_candidate': core_exact,
                   'wrapper_bit_identical_to_frozen_candidate': np.array_equal(actual, prediction),
                   'wrapper_vs_core_all_frames': value,
                   'wrapper_vs_frozen_candidate_all_frames': metrics(actual, prediction),
                   'frozen_reference_analysis_frames': [start, len(x)],
                   'wrapper_vs_idx_fixed_protocol': metrics(actual[start:], reference[start:]),
                   'core_vs_idx_fixed_protocol': metrics(core[start:], reference[start:]),
                   'core_vs_idx_archived_denominator_precision': archived_metrics(core[start:], reference[start:]),
                   'wrapper_core_gate_pass': value['relative_rms'] <= 1e-5 and value['peak_error'] <= 1e-5,
                   'wrapper_readback_gate_pass': readback_gate,
                   'segments': []}
            for a, b in zip(case['bounds'], case['bounds'][1:]):
                segment = metrics(actual[a:b], core[a:b])
                row['segments'].append({'frames': [a, b], 'wrapper_vs_core': segment,
                                        'gate_pass': segment['relative_rms'] <= 1e-5 and segment['peak_error'] <= 1e-5})
            row['all_segments_wrapper_core_gate_pass'] = all(s['gate_pass'] for s in row['segments'])
            report['cases'].append(row)
            write_report(args.report, report)
            status = 'PASS' if row['wrapper_core_gate_pass'] and readback_gate and row['all_segments_wrapper_core_gate_pass'] else 'MISMATCH'
            print(case['name'], status, 'wrapper/core', value, 'readbacks', readback_gate, flush=True)
        report['complete'] = True
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        try:
            after = snapshot(args)
            report['artifact_snapshot_after'] = after
            unchanged = before == after
        except Exception as error:
            report['artifact_snapshot_after_error'] = type(error).__name__ + ': ' + str(error)
            unchanged = False
        report['artifacts_sources_and_signature_unchanged'] = unchanged
        report['summary'] = {'cases': len(report['cases']),
                             'wrapper_core_all8_pass': len(report['cases']) == 8 and all(r['wrapper_core_gate_pass'] and r['all_segments_wrapper_core_gate_pass'] for r in report['cases']),
                             'readbacks_all8_pass': len(report['cases']) == 8 and all(r['wrapper_readback_gate_pass'] for r in report['cases']),
                             'core_all8_bit_identical_to_frozen': len(report['cases']) == 8 and all(r['core_bit_identical_to_frozen_candidate'] for r in report['cases']),
                             'wrapper_bit_identical_case_count': sum(r['wrapper_bit_identical_to_frozen_candidate'] for r in report['cases']),
                             'maximum_wrapper_core_relative_rms': max((r['wrapper_vs_core_all_frames']['relative_rms'] for r in report['cases']), default=None),
                             'maximum_wrapper_core_peak_error': max((r['wrapper_vs_core_all_frames']['peak_error'] for r in report['cases']), default=None),
                             'wrapper_vs_idx_strict_identity_passes': sum(r['wrapper_vs_idx_fixed_protocol']['strict_identity_gate_pass'] for r in report['cases'])}
        report['all_required_gates_pass'] = report['complete'] and unchanged and all(report['summary'][k] for k in ['wrapper_core_all8_pass', 'readbacks_all8_pass', 'core_all8_bit_identical_to_frozen'])
        write_report(args.report, report)
    print(json.dumps(report['summary'], indent=2), flush=True)
    return 0 if report['all_required_gates_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
