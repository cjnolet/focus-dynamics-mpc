"""Verify the actual VST3 wrapper with captured gain-stage automation streams.

Every case uses a fresh plugin, reset=False from its first audio call, and a
stable buffer size. No reference plugin is loaded and no raw audio is written.
The nine quiet Hard cases test gain-stage automation below compression onset;
they do not establish active compressor identity. Other IDX nulls are diagnostic.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from pedalboard import load_plugin

if __package__:
    from .core_host import Core, DEFAULTS
else:
    from core_host import Core, DEFAULTS


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bundle_hashes(plugin):
    return {str(p.relative_to(plugin)): digest(p) for p in sorted(plugin.rglob('*')) if p.is_file()}


def source_hashes(root):
    paths = sorted((root / 'include/focus').glob('*.hpp'))
    wrapper = root / 'plugin/processor.cpp'
    if wrapper.is_file():
        paths.append(wrapper)
    if not paths:
        raise ValueError('No DSP headers found under --source-root')
    return {str(p.relative_to(root)): digest(p) for p in paths}


def assign(plugin, controls):
    if set(plugin.parameters) != set(DEFAULTS):
        raise ValueError('VST3 parameter keys differ from the twelve IDX audio controls')
    for key, value in controls.items():
        setattr(plugin, key, value)
        actual = getattr(plugin, key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if abs(float(actual) - value) > .05:
                raise ValueError((key, value, actual))
        elif actual != value:
            raise ValueError((key, value, actual))


def metrics(actual, expected):
    if actual.shape != expected.shape or not np.isfinite(actual).all():
        raise ValueError('Invalid wrapper output shape or samples')
    residual = actual.astype(np.float64) - expected.astype(np.float64)
    reference_rms = float(np.sqrt(np.mean(expected.astype(np.float64) ** 2)))
    relative = float(np.sqrt(np.mean(residual ** 2)) / max(reference_rms, 1e-15))
    peak = float(np.max(np.abs(residual)))
    return {'relative_rms': relative, 'null_db': float(20 * np.log10(max(relative, 1e-15))),
            'peak_error': peak, 'identity_gate_pass': relative <= 1e-4 and peak <= 1e-4}


def render(plugin_path, library, x, rate, bounds, settings, buffer_size):
    if len(bounds) != len(settings) + 1 or bounds[0] != 0 or bounds[-1] != len(x):
        raise ValueError('Invalid automation bounds')
    if any(b <= a for a, b in zip(bounds, bounds[1:])) or bounds[1] < buffer_size:
        raise ValueError('First segment must establish the requested stable host buffer')
    plugin = load_plugin(str(plugin_path.resolve()))
    wrapper_parts, core_parts, lengths = [], [], []
    with Core(library, rate) as core:
        for a, b, controls in zip(bounds, bounds[1:], settings):
            assign(plugin, controls)
            # A first reset=True call flushes latency and changes the streaming
            # timeline. Never call plugin.reset() or reset=True in this verifier.
            y = plugin(x[a:b].T, rate, buffer_size=buffer_size, reset=False).T.astype(np.float32)
            if len(y) != b - a:
                raise ValueError('Host streaming changed a segment length')
            wrapper_parts.append(y)
            lengths.append(len(y))
            for start in range(a, b, buffer_size):
                core_parts.append(core.process(x[start:min(start + buffer_size, b)], controls))
        latency = core.latency
        if plugin.reported_latency_samples != latency:
            raise ValueError('Wrapper/core reported latency mismatch')
    actual = np.concatenate(wrapper_parts)
    expected = np.concatenate(core_parts)
    return actual, expected, latency, lengths


def replay_dataset(root, name, plugin, library):
    manifest_path = root / name / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    if not manifest['complete']:
        raise ValueError('Incomplete reference capture')
    rows = []
    for case in manifest['cases']:
        rate = case['rate']
        label = f"hard{abs(case['threshold']):g}" if name == 'gain-hard-offgrid-v024' else case['case']
        prefix = root / name / f'{rate}-{label}'
        input_path = prefix.with_name(prefix.name + '-input.npy')
        reference_path = prefix.with_name(prefix.name + '-reference.npy')
        if digest(input_path) != case['input_sha256'] or digest(reference_path) != case['reference_sha256']:
            raise ValueError('Captured input/reference hash changed')
        x, reference = np.load(input_path), np.load(reference_path)
        if x.dtype != np.float32 or x.ndim != 2 or x.shape[1] != 2 or not np.isfinite(x).all():
            raise ValueError('Expected finite stereo float32 input')
        actual, expected, latency, lengths = render(plugin, library, x, rate, case['bounds'],
                                                    case['settings'], case['buffer'])
        declared = case.get('reported_latency_samples', case.get('latency'))
        if declared is not None and latency != declared:
            raise ValueError('Wrapper/reference reported latency mismatch')
        rows.append({'dataset': name, 'rate': rate, 'case': label, 'buffer_size': case['buffer'],
                     'settings': case['settings'], 'bounds': case['bounds'],
                     'reported_latency_samples': latency, 'output_lengths': lengths,
                     'wrapper_vs_core': metrics(actual, expected),
                     'wrapper_vs_idx': metrics(actual, reference),
                     'input_sha256': case['input_sha256'], 'reference_sha256': case['reference_sha256']})
        print(f'Replayed {name}: {rate} Hz {label}', flush=True)
    return rows, digest(manifest_path)


def buffer_checks(plugin, library):
    rows = []
    for rate in [44100, 48000, 96000]:
        bounds = [0, 1061, 1061 + rate // 20 + 13, 1061 + 2 * (rate // 20) + 30,
                  1061 + 3 * (rate // 20) + 47]
        t = np.arange(bounds[-1]) / rate
        x = np.stack([.0002 * np.sin(2 * np.pi * 701 * t),
                      .00013 * np.sin(2 * np.pi * 1733 * t)], axis=1).astype(np.float32)
        base = DEFAULTS | {'threshold': -27., 'knee': 'Hard ', 'auto_gain': 'Manual ',
                           'priority_on_off': 'Off '}
        settings = [base | {'output': -9., 'mix': 13.},
                    base | {'output': 3., 'mix': 91., 'auto_gain': 'Auto '},
                    base | {'output': -21., 'mix': 0.},
                    base | {'output': 9., 'mix': 62., 'auto_gain': 'Auto '}]
        a, core_a, latency, _ = render(plugin, library, x, rate, bounds, settings, 37)
        b, core_b, _, _ = render(plugin, library, x, rate, bounds, settings, 512)
        rows.append({'rate': rate, 'buffers': [37, 512], 'bounds': bounds,
                     'reported_latency_samples': latency,
                     'wrapper_buffer_comparison': metrics(a, b),
                     'buffer37_wrapper_vs_core': metrics(a, core_a),
                     'buffer512_wrapper_vs_core': metrics(b, core_b)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--core-library', type=Path, required=True)
    parser.add_argument('--measurements-root', type=Path, required=True)
    parser.add_argument('--source-root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--skip-buffer-checks', action='store_true')
    args = parser.parse_args()
    before_bundle, before_sources = bundle_hashes(args.plugin), source_hashes(args.source_root)
    library_hash = digest(args.core_library)
    rows, manifests = [], {}
    for dataset in ['gain-hard-offgrid-v024', 'gain-chain-holdout-v024']:
        captured, manifest_hash = replay_dataset(args.measurements_root, dataset, args.plugin, args.core_library)
        rows.extend(captured)
        manifests[dataset] = manifest_hash
    boundaries = [] if args.skip_buffer_checks else buffer_checks(args.plugin, args.core_library)
    if before_bundle != bundle_hashes(args.plugin) or before_sources != source_hashes(args.source_root):
        raise ValueError('Plugin or source files changed during validation')
    if library_hash != digest(args.core_library):
        raise ValueError('Core library changed during validation')
    hard = [r for r in rows if r['dataset'] == 'gain-hard-offgrid-v024']
    wrapper_pass = all(r['wrapper_vs_core']['peak_error'] <= 1e-5 for r in rows)
    hard_pass = all(r['wrapper_vs_idx']['identity_gate_pass'] for r in hard)
    boundary_pass = all(r['wrapper_buffer_comparison']['peak_error'] <= 1e-6 and
                        r['buffer37_wrapper_vs_core']['peak_error'] <= 1e-5 and
                        r['buffer512_wrapper_vs_core']['peak_error'] <= 1e-5 for r in boundaries)
    report = {
        'interpretation': __doc__, 'actual_vst3_wrapper': True,
        'host_protocol': {'fresh_instance_per_case': True, 'all_calls_reset_false': True,
                          'first_segment_at_least_requested_buffer': True,
                          'no_extra_preroll_flush_or_alignment': True},
        'summary': {'pass': wrapper_pass and hard_pass and boundary_pass, 'automation_replays': len(rows),
                    'wrapper_core_peak_max': max(r['wrapper_vs_core']['peak_error'] for r in rows),
                    'wrapper_core_relative_rms_max': max(r['wrapper_vs_core']['relative_rms'] for r in rows),
                    'quiet_hard_gain_stage_reference_passes': sum(r['wrapper_vs_idx']['identity_gate_pass'] for r in hard),
                    'quiet_hard_gain_stage_reference_cases': len(hard),
                    'all_reference_diagnostic_passes': sum(r['wrapper_vs_idx']['identity_gate_pass'] for r in rows),
                    'buffer_checks': len(boundaries), 'buffer_checks_pass': boundary_pass},
        'captures_manifest_sha256': manifests, 'plugin_files_sha256': before_bundle,
        'source_files_sha256': before_sources, 'core_library_sha256': library_hash,
        'verifier_sha256': digest(Path(__file__)),
        'core_host_sha256': digest(Path(__file__).with_name('core_host.py')),
        'rows': rows, 'buffer_boundary_checks': boundaries,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['summary'], indent=2))
    raise SystemExit(0 if report['summary']['pass'] else 1)


if __name__ == '__main__':
    main()
