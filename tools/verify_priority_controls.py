"""Capture or verify independent IDX Priority/Tilt control suites.

Reference audio remains local and ignored. Fresh plugin instances, readback checks,
silent pre-roll, input/reference hashes, and exact DSP/renderer hashes are recorded.
A failed strict null gate disproves sample identity; finite passes do not prove it.
"""
import argparse
import json
import hashlib
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from compare import DEFAULTS, candidate, rms
from verify_reference import SHELL, COMPONENT, signals, measure


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def configurations(suite):
    base = DEFAULTS | {'threshold': -24., 'auto_gain': 'Manual ', 'priority_on_off': 'Off '}
    if suite == 'independent108':
        return {'base': base, 'tilt_pos': base | {'tilt': 12.}, 'tilt_neg': base | {'tilt': -12.},
                'bell_pos': base | {'priority_on_off': 'On ', 'priority': 12.},
                'bell_neg': base | {'priority_on_off': 'On ', 'priority': -12.},
                'low_pos': base | {'priority_on_off': 'On ', 'priority': 12., 'priority_type': 'Lo-Shelf '},
                'low_neg': base | {'priority_on_off': 'On ', 'priority': -12., 'priority_type': 'Lo-Shelf '},
                'bell_250': base | {'priority_on_off': 'On ', 'priority': 12., 'priority_freq': 250.},
                'bell_4000': base | {'priority_on_off': 'On ', 'priority': 12., 'priority_freq': 4000.}}
    if suite == 'controls80':
        return {'tilt12_freq250': base | {'tilt': 12., 'priority_freq': 250.},
                'tilt12_freq4000': base | {'tilt': 12., 'priority_freq': 4000.},
                'bell6': base | {'priority_on_off': 'On ', 'priority': 6.},
                'bell18': base | {'priority_on_off': 'On ', 'priority': 18.},
                'bell_neg18': base | {'priority_on_off': 'On ', 'priority': -18.},
                'low18': base | {'priority_on_off': 'On ', 'priority': 18., 'priority_type': 'Lo-Shelf '},
                'tilt6': base | {'tilt': 6.}, 'tilt_neg6': base | {'tilt': -6.},
                'hard_bell12': base | {'knee': 'Hard ', 'priority_on_off': 'On ', 'priority': 12.},
                'hard_tilt12': base | {'knee': 'Hard ', 'tilt': 12.}}
    return {'bell12_tilt12': base | {'priority_on_off': 'On ', 'priority': 12., 'tilt': 12.},
            'bell_neg12_tilt_neg12': base | {'priority_on_off': 'On ', 'priority': -12., 'tilt': -12.},
            'low12_tilt6': base | {'priority_on_off': 'On ', 'priority': 12., 'tilt': 6., 'priority_type': 'Lo-Shelf '},
            'high_neg12_tilt6': base | {'priority_on_off': 'On ', 'priority': -12., 'tilt': 6., 'priority_type': 'Hi-Shelf '}}


def probes_for(suite, rate):
    if suite != 'independent108':
        return signals(rate)
    t = np.arange(2 * rate) / rate
    return {f'tone_{frequency}': np.stack([.5 * np.sin(2 * np.pi * frequency * t)] * 2, axis=1).astype(np.float32)
            for frequency in [90, 140, 200, 350, 500, 700, 1400, 2000, 2800, 5600, 8000, 14000]}


def capture(root, suite):
    from pedalboard import load_plugin
    root.mkdir(parents=True, exist_ok=False)
    rate = 48000
    probes = probes_for(suite, rate)
    input_dir = root / str(rate) / 'input'
    input_dir.mkdir(parents=True)
    for name, x in probes.items():
        wavfile.write(input_dir / (name + '.wav'), rate, x)
    manifest = {'complete': False, 'suite': suite, 'plugin': SHELL, 'component': COMPONENT, 'captures': []}
    def render(controls, x):
        fx = load_plugin(SHELL, plugin_name=COMPONENT)
        for key, value in controls.items():
            setattr(fx, key, value)
            actual = getattr(fx, key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if abs(float(actual) - value) > .05:
                    raise ValueError((key, value, actual))
            elif actual != value:
                raise ValueError((key, value, actual))
        prefix = rate // 2
        y = fx(np.concatenate([np.zeros((prefix, 2), np.float32), x]).T, rate, reset=True).T[prefix:]
        if y.shape != x.shape or not np.isfinite(y).all():
            raise ValueError('Invalid reference output')
        return y.astype(np.float32), fx.reported_latency_samples
    for name, controls in configurations(suite).items():
        output = root / str(rate) / name
        output.mkdir()
        hashes = {}
        for probe, x in probes.items():
            y, latency = render(controls, x)
            path = output / (probe + '.wav')
            wavfile.write(path, rate, y)
            hashes[probe] = digest(path)
        repeat_name = 'noise_steps' if 'noise_steps' in probes else next(iter(probes))
        repeat, _ = render(controls, probes[repeat_name])
        first = wavfile.read(output / (repeat_name + '.wav'))[1]
        relative = rms(repeat - first) / max(rms(first), 1e-15)
        manifest['captures'].append({'rate': rate, 'name': name, 'settings': controls,
            'reported_latency_samples': latency, 'host_compensates_latency': True,
            'fresh_instance_per_probe': True, 'silent_pre_roll_samples': rate // 2,
            'repeat_error_relative_db': float(20 * np.log10(max(relative, 1e-15))),
            'reference_sha256': hashes, 'input_sha256': {p: digest(input_dir / (p + '.wav')) for p in probes}})
        (root / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        print(f'Captured {suite}: {name}', flush=True)
    manifest['complete'] = True
    (root / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


def analyze(root, exe, source_root, report_path, baseline=None):
    manifest = json.loads((root / 'manifest.json').read_text())
    if not manifest['complete']:
        raise ValueError('Incomplete reference capture')
    tracked = {'renderer': exe.resolve(), 'script': Path(__file__).resolve(),
               'manifest': root / 'manifest.json'}
    tracked.update({str(p.relative_to(source_root)): p for p in (source_root / 'include/focus').glob('*.hpp')})
    if baseline:
        tracked['baseline_renderer'] = baseline.resolve()
    hashes = {k: digest(p) for k, p in tracked.items()}
    rows = []
    for c in manifest['captures']:
        rate, group = c['rate'], c['name']
        for probe, expected in c['reference_sha256'].items():
            input_path = root / str(rate) / 'input' / (probe + '.wav')
            ref_path = root / str(rate) / group / (probe + '.wav')
            if digest(input_path) != c['input_sha256'][probe] or digest(ref_path) != expected:
                raise ValueError('Reference provenance hash mismatch')
            input_rate, x = wavfile.read(input_path)
            ref_rate, ref = wavfile.read(ref_path)
            if input_rate != rate or ref_rate != rate or x.dtype != np.float32 or ref.dtype != np.float32:
                raise ValueError('Invalid reference audio format')
            y = candidate(exe, x, c['settings'], sample_rate=rate,
                          pre_roll_samples=c.get('silent_pre_roll_samples', 0))
            result = measure(x, ref, y, rate, probe)
            result['relative_rms'] = rms(y - ref) / max(rms(ref), 1e-15)
            row = {'rate': rate, 'group': group, 'probe': probe, 'settings': c['settings'], 'result': result,
                   'reference_sha256': expected, 'input_sha256': c['input_sha256'][probe],
                   'candidate_silent_pre_roll_samples': c.get('silent_pre_roll_samples', 0)}
            if baseline:
                before = candidate(baseline, x, c['settings'], sample_rate=rate,
                                   pre_roll_samples=c.get('silent_pre_roll_samples', 0))
                row['baseline_relative_rms'] = rms(before - ref) / max(rms(ref), 1e-15)
            rows.append(row)
        print(f'Analyzed {manifest.get("suite", "priority controls")}: {group}', flush=True)
    if hashes != {k: digest(p) for k, p in tracked.items()}:
        raise ValueError('DSP, renderer, script or reference manifest changed during analysis')
    summary = {'comparisons': len(rows), 'mean_relative_rms': float(np.mean([r['result']['relative_rms'] for r in rows])),
               'identity_passes': sum(r['result']['sample_identity_gate_pass'] for r in rows)}
    groups = {g: {'mean_relative_rms': float(np.mean([r['result']['relative_rms'] for r in rows if r['group'] == g]))}
              for g in dict.fromkeys(r['group'] for r in rows)}
    if baseline:
        summary['baseline_mean_relative_rms'] = float(np.mean([r['baseline_relative_rms'] for r in rows]))
        summary['regressions_vs_baseline'] = sum(r['result']['relative_rms'] > r['baseline_relative_rms'] + 1e-9 for r in rows)
        for g in groups:
            groups[g]['baseline_mean_relative_rms'] = float(np.mean([r['baseline_relative_rms'] for r in rows if r['group'] == g]))
    output = {'interpretation': 'Failed gates disprove sample identity. Finite passes do not establish universal or perceptual identity.',
              'summary': summary, 'groups': groups, 'reference_manifest': manifest, 'sha256': hashes, 'comparisons': rows}
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(summary, indent=2))
    return summary['identity_passes'] == len(rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['capture', 'analyze'])
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--suite', choices=['independent108', 'controls80', 'simultaneous32'])
    p.add_argument('--exe', type=Path, default=Path('build/focus_render'))
    p.add_argument('--baseline', type=Path)
    p.add_argument('--source-root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--report', type=Path)
    a = p.parse_args()
    if a.command == 'capture':
        if not a.suite:
            p.error('--suite is required for capture')
        capture(a.root, a.suite)
    else:
        if not a.report:
            p.error('--report is required for analyze')
        raise SystemExit(0 if analyze(a.root, a.exe, a.source_root, a.report, a.baseline) else 1)
