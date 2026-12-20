"""Capture or verify deterministic instrument mixtures through IDX's public VST3 interface.

These procedural signals are validation probes, not recorded music or a listening test.
Keep a captured set out of fitting when reporting it as a holdout.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

from compare import DEFAULTS, candidate
from verify_reference import SHELL, COMPONENT, digest, measure


def signals(sr=48000, seed=935721, bpm=123, transpose=0):
    duration = 6
    n = sr * duration
    t = np.arange(n) / sr
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    pitch = 2 ** (transpose / 12)
    noise = rng.standard_normal((n, 2))
    high = sosfilt(butter(2, 5500, fs=sr, btype='highpass', output='sos'), noise, axis=0)
    mid = sosfilt(butter(2, [600, 4500], fs=sr, btype='bandpass', output='sos'), noise, axis=0)
    drums = np.zeros((n, 2))
    for k in range(int(duration / beat) + 1):
        age = t - k * beat
        active = age >= 0
        a = np.maximum(age, 0)
        kick = .62 * np.exp(-a * 30) * np.sin(2 * np.pi * (45 * a + 90 * (1 - np.exp(-a * 37)) / 37)) * active
        drums += kick[:, None]
        if k % 2:
            env = np.exp(-a * 24) * active
            drums += .18 * mid * env[:, None] + (.10 * np.sin(2 * np.pi * 183 * a) * env)[:, None]
    for k in range(int(duration / (beat / 2)) + 1):
        age = t - k * beat / 2
        a = np.maximum(age, 0)
        env = np.exp(-a * (80 if k % 4 else 38)) * (age >= 0)
        drums += .095 * high * env[:, None] * np.array([1, .72 if k % 2 else 1.2])
    notes = np.array([55, 65.406, 73.416, 49, 82.407, 65.406, 58.27, 73.416]) * pitch
    index = np.minimum((t / beat).astype(int), len(notes) * 3 - 1) % len(notes)
    phase = 2 * np.pi * np.cumsum(notes[index]) / sr
    env = np.exp(-np.mod(t, beat) * 5.2)
    bass = sum(np.sin(h * phase) / h for h in range(1, 18)) * .12 * env
    pluck = np.stack([sum(np.sin(h * phase * (1 + c * .00031)) * (.93 ** h) / h
                          for h in range(1, 25)) for c in range(2)], axis=1) * (.08 * env)[:, None]
    pad = np.zeros((n, 2))
    for c in range(2):
        for f in [130.813, 155.563, 195.998, 261.626, 311.127]:
            pad[:, c] += .035 * np.sin(2 * np.pi * f * pitch * (1 + (c - .5) * .0011) * t + .3 * c)
    pad *= (.5 + .5 * np.sin(np.pi * np.minimum(t / 1.5, 1) / 2))[:, None] * (.7 + .3 * np.sin(2 * np.pi * .37 * t))[:, None]
    f0 = 125 + 15 * np.sin(2 * np.pi * .23 * t) + 3 * np.sin(2 * np.pi * 5.1 * t)
    ph = 2 * np.pi * np.cumsum(f0 * pitch) / sr
    source = sum(np.sin(k * ph) / k for k in range(1, 40))
    vocal = np.zeros(n)
    for low, high_hz, gain in [(400, 800, .6), (950, 1550, .35), (2200, 3100, .2)]:
        vocal += gain * sosfilt(butter(2, [low, high_hz], btype='bandpass', fs=sr, output='sos'), source)
    words = (np.sin(2 * np.pi * 2.3 * t) > -.25) * (.55 + .45 * np.sin(2 * np.pi * .61 * t) ** 2)
    vocal *= words
    vocal = np.stack([vocal, .94 * vocal + .02 * noise[:, 1]], axis=1)
    probes = {'drum_loop': drums, 'bass_pluck': pluck + bass[:, None], 'stereo_pad': pad,
              'formant_bus': vocal + .13 * drums + .1 * pad}
    return {key: (x * .82 / max(abs(x).max(), 1e-9)).astype(np.float32) for key, x in probes.items()}


def configurations(coupled_frequency=1000):
    base = DEFAULTS | {'threshold': -24., 'auto_gain': 'Manual ', 'priority_on_off': 'Off '}
    return {'soft24': base, 'hard24': base | {'knee': 'Hard '}, 'soft36': base | {'threshold': -36.},
            'slow400': base | {'speed': 400.}, 'tilt12': base | {'tilt': 12.},
            'bell4k': base | {'priority_on_off': 'On ', 'priority': 12., 'priority_freq': 4000.},
            'coupled': base | {'priority_on_off': 'On ', 'priority': 9., 'priority_type': 'Lo-Shelf ',
                               'priority_freq': coupled_frequency, 'tilt': -8.},
            'parallel_auto': base | {'mix': 75., 'auto_gain': 'Auto ', 'output': -3.}}


def capture(root, rate=48000, seed=935721, bpm=123, transpose=0, coupled_frequency=1000):
    from dsp_lab.hosts import load_plugin
    root.mkdir(parents=True, exist_ok=False)
    (root / 'input').mkdir()
    manifest = {'complete': False, 'sample_rate': rate, 'plugin': SHELL, 'component': COMPONENT,
                'fresh_instance_per_probe': True, 'silent_pre_roll_samples': rate // 2,
                'host_compensates_latency': True, 'description': __doc__,
                'generator': {'seed': seed, 'bpm': bpm, 'transpose': transpose}, 'cases': {}}
    probes = signals(rate, seed, bpm, transpose)
    for name, x in probes.items():
        wavfile.write(root / 'input' / (name + '.wav'), rate, x)
    for name, controls in configurations(coupled_frequency).items():
        (root / name).mkdir()
        case = manifest['cases'][name] = {'settings': controls, 'probes': {}}
        for probe, x in probes.items():
            fx = load_plugin(SHELL, plugin_name=COMPONENT)
            for key, value in controls.items():
                setattr(fx, key, value)
                actual = getattr(fx, key)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    assert abs(actual - value) < .05, (key, value, actual)
                else:
                    assert actual == value, (key, value, actual)
            padded = np.pad(x, ((rate // 2, 0), (0, 0)))
            y = fx(padded.T, rate, reset=True).T[rate // 2:]
            assert y.shape == x.shape and np.isfinite(y).all()
            path = root / name / (probe + '.wav')
            wavfile.write(path, rate, y.astype(np.float32))
            case['reported_latency_samples'] = fx.reported_latency_samples
            case['probes'][probe] = {'input_sha256': digest(root / 'input' / (probe + '.wav')),
                                     'reference_sha256': digest(path)}
        (root / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        print('Captured', name, flush=True)
    manifest['complete'] = True
    (root / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


def analyze(root, exe, baseline, output):
    manifest = json.loads((root / 'manifest.json').read_text())
    if manifest.get('complete') is False:
        raise ValueError('Incomplete reference capture')
    rate = manifest['sample_rate']
    # The first local capture script used the same half-second prefix, but did
    # not record that field. New capture manifests record it explicitly.
    prefix = manifest.get('silent_pre_roll_samples', rate // 2)
    executables = {'candidate': exe} | ({'baseline': baseline} if baseline else {})
    rows = []
    for name, case in manifest['cases'].items():
        for probe, hashes in case['probes'].items():
            source = root / 'input' / (probe + '.wav')
            target = root / name / (probe + '.wav')
            if digest(source) != hashes['input_sha256'] or digest(target) != hashes['reference_sha256']:
                raise ValueError('Reference/input hashes changed')
            input_rate, x = wavfile.read(source)
            ref_rate, ref = wavfile.read(target)
            assert input_rate == ref_rate == rate
            row = {'group': name, 'probe': probe, 'settings': case['settings'], 'hashes': hashes, 'results': {}}
            for key, executable in executables.items():
                y = candidate(executable, x, case['settings'], sample_rate=rate, pre_roll_samples=prefix)
                row['results'][key] = measure(x, ref, y, rate, probe)
            rows.append(row)
        print('Analyzed', name, flush=True)
    def relative(row, key):
        return 10 ** (row['results'][key]['null_relative_db'] / 20)
    def summarize(selected):
        return {key: {'mean_relative_rms': float(np.mean([relative(r, key) for r in selected])),
                      'identity_passes': sum(r['results'][key]['sample_identity_gate_pass'] for r in selected)}
                for key in executables}
    report = {'interpretation': __doc__, 'sample_rate': rate, 'comparison_count': len(rows),
              'candidate_silent_pre_roll_samples': prefix, 'summary': summarize(rows),
              'groups': {g: summarize([r for r in rows if r['group'] == g]) for g in manifest['cases']},
              'comparisons': rows, 'reference_manifest_sha256': digest(root / 'manifest.json'),
              'executables_sha256': {k: digest(Path(v).resolve()) for k, v in executables.items()},
              'dsp_sources_sha256': {str(p): digest(p) for p in Path('include/focus').glob('*.hpp')},
              'verification_script_sha256': digest(Path(__file__))}
    if baseline:
        report['regressions'] = [{'group': r['group'], 'probe': r['probe'],
                                 'baseline': relative(r, 'baseline'), 'candidate': relative(r, 'candidate')}
                                for r in rows if relative(r, 'candidate') > relative(r, 'baseline') * 1.00001 + 1e-9]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['summary'], indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['capture', 'analyze'])
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--exe', default='build/focus_render')
    parser.add_argument('--baseline')
    parser.add_argument('--rate', type=int, choices=[44100, 48000, 96000], default=48000)
    parser.add_argument('--seed', type=int, default=935721)
    parser.add_argument('--bpm', type=float, default=123)
    parser.add_argument('--transpose', type=float, default=0)
    parser.add_argument('--coupled-frequency', type=float, default=1000)
    parser.add_argument('--report', type=Path, default=Path('measurements/musiclike-report.json'))
    args = parser.parse_args()
    if args.command == 'capture':
        capture(args.root, args.rate, args.seed, args.bpm, args.transpose, args.coupled_frequency)
    else:
        analyze(args.root, args.exe, args.baseline, args.report)
