"""Compare licensed IDX and the compiled core using identical user settings."""
import argparse
import hashlib
import itertools
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.optimize import least_squares
from scipy.signal import stft

SR = 48000
AUDIO_KEYS = {
    'bypass', 'threshold', 'auto_gain', 'output', 'speed', 'knee', 'priority',
    'tilt', 'mix', 'priority_freq', 'priority_type', 'priority_on_off',
}
DEFAULTS = {
    'bypass': False, 'threshold': 0., 'auto_gain': 'Auto ', 'output': 0.,
    'speed': 10., 'knee': 'Soft ', 'priority': 0., 'tilt': 0., 'mix': 100.,
    'priority_freq': 1000., 'priority_type': 'Bell ', 'priority_on_off': 'On ',
}
CALIBRATION_DEFAULTS = [0.9900247598, 2.9057196802, 1., 8.277108132234114]


def calibration_values(path):
    if not path:
        return list(CALIBRATION_DEFAULTS)
    values = json.loads(path.read_text())
    return [values['ratio'], values['threshold_offset'], values['release_multiplier'], values.get('knee_width', 6.)]


PROBE_NAMES = tuple(f'tone_{f}_{db}' for f, db in
                    itertools.product([60, 250, 1000, 4000, 10000], [-30, -12, -3])) + (
                        'step_80', 'step_500', 'step_3000', 'multitone', 'noise', 'burst', 'stereo')


def probe(name):
    """Generate one original three-second float32 stereo fixture, without files."""
    if name not in PROBE_NAMES:
        raise ValueError('Unknown procedural probe: ' + name)
    t = np.arange(3 * SR) / SR
    def step(f):
        return np.sin(2 * np.pi * f * t) * np.where((t > .5) & (t < 1.5), .7, .03)
    if name == 'stereo':
        return np.stack([step(80), step(3000)], axis=1).astype('float32')
    if name.startswith('tone_'):
        _, f, db = name.split('_')
        x = 10 ** (int(db) / 20) * np.sin(2 * np.pi * int(f) * t)
    elif name.startswith('step_'):
        x = step(int(name.split('_')[1]))
    elif name == 'multitone':
        x = sum(.12 * np.sin(2 * np.pi * f * t) for f in [60, 240, 1000, 4000, 10000])
    else:
        rng = np.random.default_rng(42)
        if name == 'burst':
            rng.normal(0, .08, len(t))  # Preserve the original RNG sequence.
        x = rng.normal(0, .15 if name == 'burst' else .08, len(t))
        if name == 'burst':
            x *= np.mod(t, .5) < .08
    return np.stack([x, x], axis=1).astype('float32')


def generate(root, names=PROBE_NAMES):
    """Explicit export for manual rendering; validators use probe() directly."""
    root.mkdir(parents=True, exist_ok=True)
    for name in names:
        wavfile.write(root / (name + '.wav'), SR, probe(name))


def read(path):
    sr, x = wavfile.read(path)
    if sr != SR or x.dtype != np.float32 or x.ndim != 2 or x.shape[1] != 2 or not np.isfinite(x).all():
        raise ValueError(f'Expected finite stereo float32 {SR} Hz: {path}')
    return x


def features(x, sample_rate=SR):
    f, _, z = stft(x.T, fs=sample_rate, nperseg=2048, noverlap=1536, axis=-1)
    power = np.abs(z) ** 2
    edges = [0, 100, 250, 500, 1000, 2000, 4000, 8000, 16000, sample_rate / 2 + 1]
    return np.stack([10 * np.log10(np.maximum(power[:, (f >= a) & (f < b)].sum(axis=1), 1e-10))
                     for a, b in zip(edges, edges[1:])])


def settings(path):
    supplied = json.loads(path.read_text()) if path else {}
    unknown = supplied.keys() - AUDIO_KEYS
    if unknown:
        raise ValueError(f'Unsupported audio parameters: {sorted(unknown)}. Expand Bank presets before rendering.')
    return DEFAULTS | supplied


def candidate(exe, x, controls, calibration=None, sample_rate=SR, pre_roll_samples=0):
    if int(pre_roll_samples) != pre_roll_samples or pre_roll_samples < 0:
        raise ValueError('Pre-roll must be a nonnegative integer sample count')
    prefix = int(pre_roll_samples)
    source = np.pad(x, ((prefix, 0), (0, 0))) if prefix else x
    args = [str(Path(exe).resolve()), '--sample-rate', str(sample_rate)]
    for key, value in controls.items():
        args.extend(['--' + key, str(value).lower() if isinstance(value, bool) else str(value)])
    if calibration is not None:
        for key, value in zip(['ratio', 'threshold-offset', 'release-multiplier', 'knee-width'], calibration):
            args.extend(['--calibration-' + key, str(value)])
    raw = subprocess.run(args, input=source.astype('<f4').tobytes(), stdout=subprocess.PIPE, check=True).stdout
    y = np.frombuffer(raw, dtype='<f4').reshape(-1, 2)
    if y.shape != source.shape or not np.isfinite(y).all():
        raise ValueError('Invalid candidate output')
    return y[prefix:]


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['generate', 'list', 'render', 'compare', 'tune', 'candidate'])
    p.add_argument('--inputs', type=Path, default=Path('measurements/input'))
    p.add_argument('--reference', type=Path)
    p.add_argument('--plugin-name')
    p.add_argument('--probe', choices=PROBE_NAMES, help='Export only this procedural probe')
    p.add_argument('--settings', type=Path)
    p.add_argument('--out', type=Path, default=Path('measurements/reference'))
    p.add_argument('--exe', default='build/focus_render')
    p.add_argument('--calibration', type=Path, help='Legacy pre-0.4 renderer calibration JSON (ratio, threshold_offset, release_multiplier, knee_width)')
    p.add_argument('--latency', type=int, default=0, help='Residual delay in reference WAVs; Pedalboard already compensates plugin latency')
    a = p.parse_args()
    if a.command == 'tune' and a.exe == 'build/focus_render':
        p.error('tune requires --exe pointing to an archived pre-0.4 renderer')
    if a.command == 'generate':
        generate(a.inputs, [a.probe] if a.probe else PROBE_NAMES)
        return
    paths = sorted(a.inputs.glob('*.wav'))
    if a.command != 'list' and not paths:
        raise ValueError(f'No probes found in {a.inputs}')
    if a.command in ['list', 'render']:
        from pedalboard import load_plugin
        if not a.reference:
            p.error('--reference is required')
        def load():
            return load_plugin(str(a.reference), **({'plugin_name': a.plugin_name} if a.plugin_name else {}))
        if a.command == 'list':
            for k, v in load().parameters.items():
                if k in AUDIO_KEYS or k == 'bank':
                    print(k, v)
            return
        controls = settings(a.settings)
        a.out.mkdir(parents=True, exist_ok=False)
        hashes = {}
        for path in paths:
            fx = load()
            for k, v in controls.items():
                if k not in fx.parameters:
                    raise ValueError(k)
                setattr(fx, k, v)
                actual = getattr(fx, k)
                if isinstance(v, (float, int)) and not isinstance(v, bool):
                    if not np.isclose(float(actual), v, atol=.05):
                        raise ValueError((k, v, actual))
                elif actual != v:
                    raise ValueError((k, v, actual))
            x = read(path)
            y = fx(x.T, SR, reset=True).T
            if y.shape != x.shape or not np.isfinite(y).all():
                raise ValueError(f'Invalid reference output: {path}')
            wavfile.write(a.out / path.name, SR, y.astype('float32'))
            hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest = {'plugin': str(a.reference), 'plugin_name': a.plugin_name, 'settings': controls,
                    'sample_rate': SR, 'reported_latency_samples': fx.reported_latency_samples,
                    'host_latency_compensation': True, 'input_sha256': hashes}
        (a.out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        return
    if a.command == 'candidate':
        controls = settings(a.settings)
        a.out.mkdir(parents=True, exist_ok=False)
        for path in paths:
            y = candidate(a.exe, read(path), controls, calibration_values(a.calibration) if a.calibration else None)
            wavfile.write(a.out / path.name, SR, y)
        return
    manifest = json.loads((a.out / 'manifest.json').read_text())
    controls = settings(a.settings) if a.settings else DEFAULTS | manifest['settings']
    if controls != DEFAULTS | manifest['settings']:
        raise ValueError('Candidate and reference must use identical user settings')
    initial = calibration_values(a.calibration) if a.calibration or a.command == 'tune' else None
    cases = []
    for path in paths:
        expected = manifest.get('input_sha256', {}).get(path.name)
        if expected and hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Input differs from reference capture: {path}')
        x, y = read(path), read(a.out / path.name)
        if x.shape != y.shape or not 0 <= a.latency < len(x):
            raise ValueError('Invalid length or latency')
        cases.append((path.name, x, features(y[a.latency:])))
    if len(cases) < 5:
        raise ValueError('Need at least five probes')
    def residual(v, subset):
        result = []
        for _, x, target in subset:
            y = candidate(a.exe, x, controls, v)
            if a.latency:
                y = y[:-a.latency]
            prediction = features(y)
            result.append((prediction - target)[target > -85])
        return np.concatenate(result)
    train = [c for i, c in enumerate(cases) if i % 5 != 0]
    test = [c for i, c in enumerate(cases) if i % 5 == 0]
    if a.command == 'compare':
        report = {'settings': controls, 'spectral_rmse_db': {c[0]: rms(residual(initial, [c])) for c in cases},
                  'training_db': rms(residual(initial, train)), 'holdout_db': rms(residual(initial, test)),
                  'holdout': [c[0] for c in test]}
        (a.out / 'comparison.json').write_text(json.dumps(report, indent=2) + '\n')
    else:
        fit = least_squares(lambda v: residual(v, train), initial,
                            bounds=([.05, -18, 1, 1], [.99, 18, 40, 72]), max_nfev=20, diff_step=.02)
        report = dict(zip(['ratio', 'threshold_offset', 'release_multiplier', 'knee_width'], map(float, fit.x)))
        report.update({'settings': controls, 'baseline_holdout_db': rms(residual(initial, test)),
                       'fitted_holdout_db': rms(residual(fit.x, test)), 'training_db': rms(fit.fun),
                       'holdout': [c[0] for c in test], 'optimizer_success': bool(fit.success),
                       'optimizer_message': fit.message})
        (a.out / 'fit.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
