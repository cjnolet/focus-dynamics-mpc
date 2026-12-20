"""Replay measured active control streams through actual Focus VST3 and core.

Fresh plugin per case, reset=False on EVERY call, captured stable buffer, raw
latency retained. No pre-roll, flush, output trimming, time/phase alignment or
scalar gain fitting. Reference agreement is diagnostic; wrapper/core parity is
the integration gate. No reference plugin is loaded or raw audio published.
"""
import argparse
import hashlib
import json
import platform
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from pedalboard import load_plugin

if __package__:
    from .core_host import Core, DEFAULTS
    from .vst3_controls import set_controls_precisely, raw_controls
else:
    from core_host import Core, DEFAULTS
    from vst3_controls import set_controls_precisely, raw_controls


@dataclass
class Case:
    dataset: str
    name: str
    root: Path
    input_path: Path
    reference_path: Path
    input_sha256: str
    reference_sha256: str
    rate: int
    buffer: int
    bounds: list
    controls: list
    latency: int
    conditioning: int
    analysis_end: int | None = None
    baseline_conditioned: dict | None = None
    reference_repeat: dict | None = None
    reference_parameter_readbacks: list | None = None


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_json(path):
    return json.loads(Path(path).read_text())


def file_hashes(root):
    return {str(p.relative_to(root)): digest(p)
            for p in sorted(root.rglob('*')) if p.is_file()}


def source_hashes(root):
    paths = list((root / 'include/focus').glob('*.hpp'))
    paths += [root / name for name in ['plugin/processor.cpp', 'tools/core_stream.cpp']
              if (root / name).is_file()]
    if not paths:
        raise ValueError('Expected DSP headers under source-root/include/focus')
    return {str(p.relative_to(root)): digest(p) for p in sorted(paths)}


def declared_repeat(row):
    return row.get('reference_repeat', row.get('repeat'))


def baseline_conditioned(row):
    value = row.get('results', {}).get('baseline', {})
    return value.get('after_conditioning', value.get('conditioned', value if 'relative_rms' in value else None))


def dataset_cases(root, label, schema):
    """Parse explicit capture schemas without importing capture scripts."""
    manifest_path = root / 'manifest.json'
    manifest = load_json(manifest_path)
    if not manifest.get('complete', False):
        raise ValueError(f'Incomplete reference manifest: {label}')
    cases = []
    for row in manifest['cases']:
        if schema == 'full_audio':
            name = row['case']
            rate = manifest['sample_rate']
            bounds = manifest['bounds']
            controls = row['settings']
            conditioning = manifest.get('initial_conditioning_frames', bounds[1])
            input_path, ref_path = root / f'{name}-input.npy', root / f'{name}-reference.npy'
            latency = row['reported_latency_samples']
            end = None
        elif schema in ['control_holdout', 'neutral_discriminator']:
            name = row['name']
            rate = row.get('sample_rate', manifest.get('sample_rate'))
            bounds, controls = row['bounds'], row['controls']
            conditioning = bounds[1] if len(controls) > 1 else rate // 2
            input_path, ref_path = root / f'{name}-input.npy', root / f'{name}-reference.npy'
            latency, end = row['latency'], None
            if schema == 'neutral_discriminator' and len(controls) == 1:
                conditioning, end = int(rate), round(1.75 * rate)
        elif schema == 'zero_threshold':
            name = row['knee'].strip()
            rate, bounds, controls = manifest['sample_rate'], manifest['bounds'], row['settings']
            conditioning = bounds[1]
            input_path, ref_path = root / 'input.npy', root / f'{name}-reference.npy'
            latency, end = row['latency'], None
        elif schema in ['near_zero_static', 'threshold_precision']:
            name = f"threshold{row['threshold']:g}"
            rate = manifest['sample_rate']
            controls = [row['readbacks'] | {'threshold': row['threshold']}]
            input_path, ref_path = root / 'input.npy', root / f"t{row['threshold']:g}-reference.npy"
            shape = np.load(input_path, mmap_mode='r').shape
            bounds = [0, shape[0]]
            conditioning, end = manifest['analysis_frames']
            latency = row['latency']
        else:
            raise ValueError(f'Unknown reference schema: {schema}')
        cases.append(Case(label, name, root, input_path, ref_path,
                          row.get('input_sha256', manifest.get('input_sha256')),
                          row['reference_sha256'], int(rate), int(manifest.get('buffer', 128)),
                          list(map(int, bounds)), [DEFAULTS | p for p in controls],
                          int(latency), int(conditioning), end,
                          baseline_conditioned(row), declared_repeat(row),
                          row.get('readbacks') if isinstance(row.get('readbacks'), list) else [row['readbacks']] if 'readbacks' in row else None))
    return cases, digest(manifest_path)


def validate_case(case):
    if digest(case.input_path) != case.input_sha256:
        raise ValueError(f'Input hash changed: {case.dataset}/{case.name}')
    if digest(case.reference_path) != case.reference_sha256:
        raise ValueError(f'Reference hash changed: {case.dataset}/{case.name}')
    x, reference = np.load(case.input_path), np.load(case.reference_path)
    if x.dtype != np.float32 or reference.dtype != np.float32:
        raise ValueError('Expected captured float32 arrays')
    if x.shape != reference.shape or x.ndim != 2 or x.shape[1] != 2:
        raise ValueError('Expected equal finite stereo input/reference arrays')
    if not np.isfinite(x).all() or not np.isfinite(reference).all():
        raise ValueError('Nonfinite captured audio')
    if len(case.bounds) != len(case.controls) + 1 or case.bounds[0] != 0 or case.bounds[-1] != len(x):
        raise ValueError('Invalid event plan')
    if any(b <= a for a, b in zip(case.bounds, case.bounds[1:])):
        raise ValueError('Non-increasing event plan')
    if case.bounds[1] < case.buffer:
        raise ValueError('First segment does not establish captured host buffer')
    end = len(x) if case.analysis_end is None else int(case.analysis_end)
    if not 0 <= case.conditioning < end <= len(x):
        raise ValueError('Invalid fixed analysis window')
    if any(set(p) != set(DEFAULTS) for p in case.controls):
        raise ValueError('Capture controls differ from the twelve IDX audio parameters')
    return x, reference


def assign(plugin, settings):
    result = set_controls_precisely(plugin, settings)
    return result['displayed'], result['actual_raw'], result['issues']


def metrics(actual, expected):
    if actual.shape != expected.shape or not actual.size or not np.isfinite(actual).all() or not np.isfinite(expected).all():
        raise ValueError('Invalid output shape/samples/window')
    residual = actual.astype(np.float64) - expected.astype(np.float64)
    ref_rms = float(np.sqrt(np.mean(expected.astype(np.float64) ** 2)))
    error_rms = float(np.sqrt(np.mean(residual ** 2)))
    relative = error_rms / max(ref_rms, 1e-20)
    peak = float(np.max(np.abs(residual)))
    return {'reference_rms': ref_rms, 'error_rms': error_rms,
            'relative_rms': relative, 'null_db': float(20 * np.log10(max(relative, 1e-15))),
            'peak_error': peak, 'strict_identity_gate_pass': relative <= 1e-4 and peak <= 1e-4}


def gate_wrapper(value):
    return value['peak_error'] <= 1e-5 and (value['reference_rms'] < 1e-8 or value['relative_rms'] <= 1e-4)


def render(case, x, plugin_path, core_library):
    plugin = load_plugin(str(plugin_path.resolve()))
    parts, cores, readbacks, raw_values, issues, lengths, latencies = [], [], [], [], [], [], []
    with Core(core_library, case.rate) as core:
        if core.latency != case.latency:
            raise ValueError('Final core/reference declared latency mismatch')
        for a, b, settings in zip(case.bounds, case.bounds[1:], case.controls):
            displayed, raw, problems = assign(plugin, settings)
            readbacks.append(displayed)
            raw_values.append(raw)
            issues.append(problems)
            # Never reset the plugin, even on the first call. Preserve each
            # event segment and the exact captured buffer/partial-block plan.
            y = plugin(x[a:b].T, case.rate, buffer_size=case.buffer, reset=False).T.astype(np.float32)
            if y.shape != (b - a, 2) or not np.isfinite(y).all():
                raise ValueError('Actual VST3 changed streaming lengths/samples')
            parts.append(y)
            lengths.append(len(y))
            latencies.append(int(plugin.reported_latency_samples))
            if latencies[-1] != core.latency:
                raise ValueError('Actual VST3/core/reference latency mismatch')
            for start in range(a, b, case.buffer):
                cores.append(core.process(x[start:min(start + case.buffer, b)], settings))
    return np.concatenate(parts), np.concatenate(cores), readbacks, raw_values, issues, lengths, latencies


def analyze(case, actual, core, reference, readbacks, raw_values, issues, lengths, latencies):
    end = len(actual) if case.analysis_end is None else int(case.analysis_end)
    row = {'dataset': case.dataset, 'case': case.name, 'sample_rate': case.rate,
           'buffer_size': case.buffer, 'bounds': case.bounds, 'settings': case.controls,
           'output_lengths': lengths, 'latency_readbacks': latencies,
           'wrapper_parameter_readbacks': readbacks,
           'wrapper_raw_parameter_values': raw_values,
           'wrapper_raw_parameter_requests': [raw_controls(p) for p in case.controls],
           'wrapper_parameter_readback_issues': issues,
           'analysis_window_frames': [case.conditioning, end],
           'input_sha256': case.input_sha256, 'reference_sha256': case.reference_sha256,
           'reference_repeat': case.reference_repeat,
           'reference_parameter_readbacks': case.reference_parameter_readbacks,
           'archived_baseline_conditioned': case.baseline_conditioned,
           'wrapper_vs_core': metrics(actual, core), 'wrapper_vs_idx': metrics(actual, reference),
           'conditioned_wrapper_vs_core': metrics(actual[case.conditioning:end], core[case.conditioning:end]),
           'conditioned_wrapper_vs_idx': metrics(actual[case.conditioning:end], reference[case.conditioning:end]),
           'conditioned_core_vs_idx': metrics(core[case.conditioning:end], reference[case.conditioning:end]),
           'segments': [], 'fixed_raw_event_windows': []}
    for index, (a, b) in enumerate(zip(case.bounds, case.bounds[1:])):
        row['segments'].append({'segment': index, 'start': a, 'end': b,
                                'wrapper_vs_core': metrics(actual[a:b], core[a:b]),
                                'wrapper_vs_idx': metrics(actual[a:b], reference[a:b])})
        if index > 0:
            first_end = min(b, a + round(.05 * case.rate))
            late_start = min(b - 1, a + round(.08 * case.rate))
            row['fixed_raw_event_windows'].append({
                'segment': index, 'raw_boundary_sample': a,
                'first50ms_frames': [a, first_end],
                'first50ms_wrapper_vs_idx': metrics(actual[a:first_end], reference[a:first_end]),
                'late_after80ms_frames': [late_start, b],
                'late_after80ms_wrapper_vs_idx': metrics(actual[late_start:b], reference[late_start:b])})
    row['wrapper_core_gate_pass'] = gate_wrapper(row['wrapper_vs_core'])
    row['wrapper_readback_gate_pass'] = not any(issues)
    return row


def validate_signature(plugin):
    if platform.system() != 'Darwin':
        return {'checked': False, 'reason': 'codesign validation is specific to macOS'}
    result = subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(plugin)],
                            capture_output=True, text=True, check=False)
    if result.returncode:
        raise ValueError('Final VST3 signature is invalid: ' + result.stderr.strip())
    return {'checked': True, 'pass': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path)
    parser.add_argument('--core-library', type=Path)
    parser.add_argument('--source-root', type=Path)
    parser.add_argument('--full-audio-root', type=Path, required=True)
    parser.add_argument('--control-root', type=Path, required=True)
    parser.add_argument('--include-zero-edge', action='store_true')
    parser.add_argument('--include-static-neutral', action='store_true')
    parser.add_argument('--include-neutral-discriminators', action='store_true')
    parser.add_argument('--include-threshold-precision', action='store_true')
    parser.add_argument('--expected-binary-sha256')
    parser.add_argument('--case-report-dir', '--private-audio-out', dest='private_audio_out', type=Path,
                        help='Optional per-case JSON metrics only; legacy audio-out alias no longer saves sample arrays')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--validate-inputs-only', action='store_true')
    parser.add_argument('--precision-first', action='store_true')
    args = parser.parse_args()
    datasets = [(args.full_audio_root, 'active_automation', 'full_audio'),
                (args.control_root / 'holdout', 'fresh_control_holdouts', 'control_holdout')]
    if args.include_zero_edge:
        datasets.append((args.control_root / 'zero-threshold', 'threshold_zero_edge', 'zero_threshold'))
    if args.include_static_neutral:
        datasets.append((args.control_root / 'near-zero-static', 'near_zero_static', 'near_zero_static'))
    if args.include_neutral_discriminators:
        datasets.append((args.control_root / 'neutral-discriminators', 'neutral_discriminators', 'neutral_discriminator'))
    if args.include_threshold_precision:
        datasets.append((args.control_root / 'threshold-precision', 'threshold_precision', 'threshold_precision'))
    cases, manifests = [], {}
    for root, label, schema in datasets:
        captured, manifest_hash = dataset_cases(root, label, schema)
        cases.extend(captured)
        manifests[label] = {'sha256': manifest_hash, 'cases': len(captured), 'schema': schema}
    if args.precision_first:
        cases.sort(key=lambda c: (c.dataset != 'threshold_precision', c.name != 'mid_static'))
    # Validate all referenced arrays before any host/plugin/library is loaded.
    for case in cases:
        validate_case(case)
    if args.validate_inputs_only:
        report = {'input_validation_only': True, 'cases': len(cases), 'manifests': manifests}
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report, indent=2))
        return
    if not args.plugin or not args.core_library or not args.source_root:
        parser.error('plugin, core-library and source-root are required for actual VST3 validation')
    signature = validate_signature(args.plugin)
    before_bundle, before_sources = file_hashes(args.plugin), source_hashes(args.source_root)
    core_hash = digest(args.core_library)
    binaries = {k: v for k, v in before_bundle.items() if k.startswith('Contents/MacOS/')}
    if args.expected_binary_sha256 and args.expected_binary_sha256 not in binaries.values():
        raise ValueError('Final signed plugin binary hash differs from the expected value')
    rows = []
    for case in cases:
        x, reference = validate_case(case)
        actual, core, backs, raw, issues, lengths, latencies = render(case, x, args.plugin, args.core_library)
        rows.append(analyze(case, actual, core, reference, backs, raw, issues, lengths, latencies))
        if args.private_audio_out:
            folder = args.private_audio_out / case.dataset
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f'{case.name}-metrics.json').write_text(json.dumps(rows[-1], indent=2) + '\n')
        print(f'Replayed actual VST3 {case.dataset}/{case.name}', flush=True)
    if before_bundle != file_hashes(args.plugin) or before_sources != source_hashes(args.source_root):
        raise ValueError('Bundle or source changed during final wrapper verification')
    if core_hash != digest(args.core_library):
        raise ValueError('Core library changed during verification')
    for root, label, _ in datasets:
        if digest(root / 'manifest.json') != manifests[label]['sha256']:
            raise ValueError('Reference manifest changed during verification')
    passed = all(row['wrapper_core_gate_pass'] and row['wrapper_readback_gate_pass'] for row in rows)
    report = {'interpretation': __doc__, 'actual_vst3_wrapper': True,
              'host_protocol': {'fresh_instance_per_case': True, 'all_calls_reset_false': True,
                                'captured_buffer_and_event_bounds': True,
                                'raw_declared_latency_retained': True,
                                'assignment': 'Public normalized VST3 values from JUCE linear/skewed physical ranges; original requested core controls unchanged',
                                'no_preroll_flush_trim_alignment_or_gainfit': True},
              'summary': {'wrapper_core_pass': all(row['wrapper_core_gate_pass'] for row in rows),
                          'wrapper_readbacks_pass': all(row['wrapper_readback_gate_pass'] for row in rows),
                          'pass': passed, 'automation_and_edge_cases': len(rows),
                          'maximum_wrapper_core_peak_error': max(r['wrapper_vs_core']['peak_error'] for r in rows),
                          'maximum_wrapper_core_relative_rms': max(r['wrapper_vs_core']['relative_rms'] for r in rows),
                          'conditioned_idx_strict_passes': sum(r['conditioned_wrapper_vs_idx']['strict_identity_gate_pass'] for r in rows),
                          'idx_comparison_scope': 'Named finite reference gates only; active compressor and automation sonic identity remain unproven.',
                          'conditioned_idx_by_dataset': {label: {
                              'cases': sum(r['dataset'] == label for r in rows),
                              'mean_relative_rms': float(np.mean([r['conditioned_wrapper_vs_idx']['relative_rms'] for r in rows if r['dataset'] == label])),
                              'strict_reference_passes': sum(r['conditioned_wrapper_vs_idx']['strict_identity_gate_pass'] for r in rows if r['dataset'] == label)}
                              for label in manifests}},
              'reference_manifests': manifests, 'signature': signature,
              'plugin_files_sha256': before_bundle, 'source_files_sha256': before_sources,
              'core_library_sha256': core_hash, 'verifier_sha256': digest(Path(__file__)),
              'core_host_sha256': digest(Path(__file__).with_name('core_host.py')),
              'vst3_controls_sha256': digest(Path(__file__).with_name('vst3_controls.py')), 'rows': rows}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['summary'], indent=2))
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
