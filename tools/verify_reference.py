"""Capture licensed IDX control sweeps and test waveform, gain, phase and dynamics.

Reference WAVs remain local. A failed null test disproves sample identity; finite
passing tests alone cannot establish universal or perceptual identity.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate, correlation_lags
from compare import DEFAULTS, candidate, features, rms

SHELL = '/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3'
COMPONENT = 'IDX Intelligent Dynamics Stereo'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def db(value):
    return float(20 * np.log10(max(float(value), 1e-15)))


def signals(rate):
    t = np.arange(2 * rate) / rate
    rng = np.random.default_rng(81423)
    result = {f'tone_{f}': np.stack([.5 * np.sin(2 * np.pi * f * t)] * 2, axis=1)
              for f in [60, 250, 1000, 4000, 10000]}
    noise = rng.normal(0, .12, (len(t), 2))
    envelope = np.where(t < .4, .1, np.where(t < 1., 1., np.where(t < 1.4, .2, .7)))
    result['noise_steps'] = noise * envelope[:, None]
    result['stereo_steps'] = np.stack([
        .6 * np.sin(2 * np.pi * 100 * t) * np.where(t < .8, .1, 1.),
        .3 * np.sin(2 * np.pi * 3200 * t) * np.where(t < 1.2, 1., .1)], axis=1)
    # Deterministic synthesized bus, not a recording or a listening validation.
    phase = np.mod(t, .5)
    kick = .5 * np.exp(-phase * 35) * np.sin(2 * np.pi * (45 * phase + 45 * (1 - np.exp(-phase * 30)) / 30))
    bass = sum(.055 / n * np.sin(2 * np.pi * 65.406 * n * t) for n in range(1, 12))
    hats = rng.normal(0, .04, (len(t), 2)) * np.exp(-np.mod(t, .125) * 80)[:, None]
    chords = np.stack([sum(.035 * np.sin(2 * np.pi * f * (1 + c * .0007) * t)
                          for f in [261.626, 311.127, 391.995, 523.251]) for c in range(2)], axis=1)
    result['synthetic_bus'] = (kick + bass)[:, None] + hats + chords * (.6 + .4 * np.sin(2 * np.pi * 2 * t))[:, None]
    return {name: x.astype(np.float32) for name, x in result.items()}


def configurations():
    base = DEFAULTS | {'threshold': -24., 'auto_gain': 'Manual ', 'priority_on_off': 'Off '}
    cases = {'reset': DEFAULTS, 'bypass': base | {'bypass': True}, 'soft24': base,
             'hard24': base | {'knee': 'Hard '}, 'soft12': base | {'threshold': -12.},
             'soft36': base | {'threshold': -36.}, 'speed1': base | {'speed': 1.},
             'speed100': base | {'speed': 100.}, 'speed400': base | {'speed': 400.},
             'auto24': base | {'auto_gain': 'Auto '}, 'mix0': base | {'mix': 0.},
             'mix50': base | {'mix': 50.}, 'output6': base | {'output': 6.},
             'tilt_off': base | {'tilt': 12.}, 'tilt_on': base | {'tilt': 12., 'priority_on_off': 'On '},
             'tilt_negative': base | {'tilt': -12.},
             'priority_freq250': base | {'priority_on_off': 'On ', 'priority': 12., 'priority_freq': 250.},
             'priority_freq4000': base | {'priority_on_off': 'On ', 'priority': 12., 'priority_freq': 4000.},
             'ceiling': DEFAULTS | {'auto_gain': 'Manual ', 'output': 24.}}
    for shape, value in [('bell', 'Bell '), ('low', 'Lo-Shelf '), ('high', 'Hi-Shelf ')]:
        for gain in [-12., 12.]:
            cases[f'priority_{shape}_{gain:g}'] = base | {'priority_on_off': 'On ', 'priority': gain, 'priority_type': value}
    return cases


def capture(root, rates, selected_names=None):
    from pedalboard import load_plugin
    def render(controls, x, rate):
        # A fresh instance avoids state retained by some Waves bypass paths.
        # Silent pre-roll settles parameter ramps before measuring steady settings.
        fx = load_plugin(SHELL, plugin_name=COMPONENT)
        for key, value in controls.items():
            if key not in fx.parameters:
                raise ValueError(key)
            setattr(fx, key, value)
            actual = getattr(fx, key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if abs(actual - value) > .05:
                    raise ValueError((key, value, actual))
            elif actual != value:
                raise ValueError((key, value, actual))
        prefix = rate // 2
        padded = np.concatenate([np.zeros((prefix, 2), dtype=np.float32), x])
        y = fx(padded.T, rate, reset=True).T[prefix:].astype(np.float32)
        return y, fx.reported_latency_samples

    root.mkdir(parents=True, exist_ok=False)
    captures = []
    for rate in rates:
        probes = signals(rate)
        input_dir = root / str(rate) / 'input'
        input_dir.mkdir(parents=True)
        for name, x in probes.items():
            wavfile.write(input_dir / (name + '.wav'), rate, x)
        cases = configurations()
        if selected_names:
            cases = {k: cases[k] for k in selected_names}
        elif rate != 48000:
            cases = {k: cases[k] for k in ['reset', 'soft24', 'hard24']}
        for name, controls in cases.items():
            output = root / str(rate) / name
            output.mkdir()
            hashes = {}
            for probe, x in probes.items():
                y, latency = render(controls, x, rate)
                if y.shape != x.shape or not np.isfinite(y).all():
                    raise ValueError('Invalid reference output')
                path = output / (probe + '.wav')
                wavfile.write(path, rate, y)
                hashes[probe] = digest(path)
            # Independent-instance repeatability also checks the reference noise floor.
            first = probes['noise_steps']
            previous = wavfile.read(output / 'noise_steps.wav')[1]
            repeated, _ = render(controls, first, rate)
            repeat_error = rms(repeated - previous)
            captures.append({'rate': rate, 'name': name, 'settings': controls,
                             'reported_latency_samples': latency,
                             'host_compensates_latency': True,
                             'fresh_instance_per_probe': True, 'silent_pre_roll_samples': rate // 2,
                             'repeat_error_relative_db': db(repeat_error / max(rms(previous), 1e-15)),
                             'reference_sha256': hashes,
                             'input_sha256': {p: digest(input_dir / (p + '.wav')) for p in probes}})
            print(f'Captured {rate} Hz {name}', flush=True)
            # Save progress so a failed capture can be diagnosed without pretending it completed.
            (root / 'manifest.json').write_text(json.dumps({'complete': False, 'plugin': SHELL, 'component': COMPONENT,
                                                           'captures': captures}, indent=2) + '\n')
    (root / 'manifest.json').write_text(json.dumps({'complete': True, 'plugin': SHELL, 'component': COMPONENT,
                                                   'captures': captures}, indent=2) + '\n')


def transfer(x, y, rate, frequency):
    a = np.fft.rfft(x[-rate:, 0].astype(np.float64))
    b = np.fft.rfft(y[-rate:, 0].astype(np.float64))
    response = b[frequency] / a[frequency]
    harmonic_power = sum(abs(b[k * frequency]) ** 2 for k in range(2, int(rate / 2 / frequency) + 1))
    return {'gain_db': db(abs(response)), 'phase_degrees': float(np.angle(response, deg=True)),
            'thd_db': db(np.sqrt(harmonic_power) / max(abs(b[frequency]), 1e-15))}


def measure(x, reference, focus, rate, probe):
    if reference.shape != x.shape or focus.shape != x.shape or not np.isfinite(reference).all() or not np.isfinite(focus).all():
        raise ValueError('Invalid waveform comparison')
    residual = focus - reference
    target = features(reference, rate)
    mask = target > -85
    frames = len(x) // (rate // 100)
    def envelope(y):
        return np.sqrt(np.mean(y[:frames * (rate // 100)].reshape(frames, rate // 100, 2).astype(np.float64) ** 2, axis=1))
    ref_envelope = envelope(reference)
    focus_envelope = envelope(focus)
    active = ref_envelope > 1e-4
    envelope_difference = (20 * np.log10(np.maximum(focus_envelope, 1e-10) / np.maximum(ref_envelope, 1e-10)))[active]
    result = {'null_relative_db': db(rms(residual) / max(rms(reference), 1e-15)),
              'peak_absolute_error': float(np.max(np.abs(residual))),
              'rms_gain_difference_db': db(rms(focus) / max(rms(reference), 1e-15)),
              'spectral_rmse_db': rms((features(focus, rate) - target)[mask]) if np.any(mask) else 0.,
              'envelope_rmse_db': rms(envelope_difference) if len(envelope_difference) else 0.}
    result['sample_identity_gate_pass'] = result['null_relative_db'] <= -80 and result['peak_absolute_error'] <= 1e-4
    if probe.startswith('tone_'):
        freq = int(probe.split('_')[1])
        result['reference_transfer'] = transfer(x, reference, rate, freq)
        result['focus_transfer'] = transfer(x, focus, rate, freq)
    if probe == 'noise_steps':
        correlation = correlate(reference[:, 0], x[:, 0], method='fft')
        lags = correlation_lags(len(reference), len(x))
        result['reference_input_correlation_lag_samples'] = int(lags[np.argmax(np.abs(correlation))])
    return result


def analyze(root, exe, report_path, source_root=None):
    source_root = Path(source_root) if source_root else Path(__file__).resolve().parents[1]
    manifest = json.loads((root / 'manifest.json').read_text())
    if not manifest['complete']:
        raise ValueError('Capture did not complete')
    report = {'reference': manifest['plugin'], 'component': manifest['component'],
              'sample_identity_gate': {'maximum_relative_residual_db': -80, 'maximum_absolute_sample_error': 1e-4},
              'interpretation': 'A failure disproves sample identity; a finite pass does not prove universal/perceptual identity.',
              'captures': []}
    for case in manifest['captures']:
        rate, name = case['rate'], case['name']
        output = {'rate': rate, 'name': name, 'settings': case['settings'],
                  'reported_latency_samples': case['reported_latency_samples'],
                  'fresh_instance_per_probe': case.get('fresh_instance_per_probe', False),
                  'silent_pre_roll_samples': case.get('silent_pre_roll_samples', 0),
                  'candidate_silent_pre_roll_samples': case.get('silent_pre_roll_samples', 0),
                  'reference_repeat_relative_db': case['repeat_error_relative_db'], 'probes': {}}
        for probe, expected_hash in case['reference_sha256'].items():
            input_path = root / str(rate) / 'input' / (probe + '.wav')
            reference_path = root / str(rate) / name / (probe + '.wav')
            if digest(input_path) != case['input_sha256'][probe] or digest(reference_path) != expected_hash:
                raise ValueError('Capture hashes changed')
            input_rate, x = wavfile.read(input_path)
            ref_rate, ref = wavfile.read(reference_path)
            if input_rate != rate or ref_rate != rate:
                raise ValueError('Sample rate mismatch')
            y = candidate(exe, x, case['settings'], sample_rate=rate,
                          pre_roll_samples=case.get('silent_pre_roll_samples', 0))
            output['probes'][probe] = measure(x, ref, y, rate, probe)
        output['all_probes_pass'] = all(p['sample_identity_gate_pass'] for p in output['probes'].values())
        report['captures'].append(output)
        print(f'Analyzed {rate} Hz {name}: {"PASS" if output["all_probes_pass"] else "DIFFERENT"}', flush=True)
    probes = [p for c in report['captures'] for p in c['probes'].values()]
    report['summary'] = {'captures': len(report['captures']), 'probe_comparisons': len(probes),
                         'sample_identity_passes': sum(p['sample_identity_gate_pass'] for p in probes),
                         'sample_identity_failures': sum(not p['sample_identity_gate_pass'] for p in probes),
                         'all_pass': all(p['sample_identity_gate_pass'] for p in probes)}
    report['core_source_sha256'] = digest(source_root / 'include/focus/dynamics.hpp')
    report['dsp_sources_sha256'] = {str(p.relative_to(source_root)): digest(p) for p in (source_root / 'include/focus').glob('*.hpp')}
    report['renderer_sha256'] = digest(Path(exe).resolve())
    report['verification_script_sha256'] = digest(Path(__file__))
    report['reference_manifest_sha256'] = digest(root / 'manifest.json')
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['summary'], indent=2))
    return report['summary']['all_pass']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['capture', 'analyze'])
    parser.add_argument('--root', type=Path, default=Path('measurements/verification-v1'))
    parser.add_argument('--rates', type=int, nargs='+', default=[44100, 48000, 96000])
    parser.add_argument('--cases', nargs='+', choices=sorted(configurations()), help='Capture only these settings')
    parser.add_argument('--exe', default='build/focus_render')
    parser.add_argument('--source-root', type=Path, default=Path(__file__).resolve().parents[1],
                        help='Source tree corresponding to --exe; required when analyzing an older renderer')
    parser.add_argument('--report', type=Path, default=Path('docs/measurements/2026-12-15-waveform-verification.json'))
    args = parser.parse_args()
    if args.command == 'capture':
        capture(args.root, args.rates, args.cases)
    else:
        raise SystemExit(0 if analyze(args.root, args.exe, args.report, args.source_root) else 1)
