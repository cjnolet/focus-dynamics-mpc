"""Measure licensed IDX with a settled stepped-tone signal; retain WAVs locally."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from dsp_lab.hosts import load_plugin
from compare import DEFAULTS

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--reference', default='/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3')
parser.add_argument('--plugin-name', default='IDX Intelligent Dynamics Stereo')
a = parser.parse_args()
a.out.mkdir(parents=True, exist_ok=False)
rate = 48000
frequencies = np.unique(np.r_[np.geomspace(35, 18000, 128), np.linspace(80, 2000, 65), 1000.])
dwell, gap = rate // 2, rate // 10
segment = dwell + gap
t = np.arange(dwell) / rate
x = np.zeros((len(frequencies) * segment, 2), np.float32)
for i, frequency in enumerate(frequencies):
    x[i * segment + gap:(i + 1) * segment] = (.5 * np.sin(2 * np.pi * frequency * t))[:, None]
wavfile.write(a.out / 'input.wav', rate, x)
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report = {'rate': rate, 'frequencies': frequencies.tolist(), 'dwell_samples': dwell, 'gap_samples': gap,
          'reference_component': a.plugin_name, 'reference_shell': a.reference,
          'method': 'Fresh instance per knee mode; continuous stepped tones with silent gaps. Fit final 0.25 s of each tone.',
          'input_sha256': digest(a.out / 'input.wav'), 'cases': {}}
for knee in ['Hard ', 'Soft ']:
    controls = DEFAULTS | {'threshold': -24., 'auto_gain': 'Manual ', 'knee': knee, 'priority_on_off': 'Off '}
    plugin = load_plugin(a.reference, plugin_name=a.plugin_name)
    for key, value in controls.items():
        setattr(plugin, key, value)
        actual = getattr(plugin, key)
        if isinstance(value, (float, int)) and not isinstance(value, bool):
            if abs(actual - value) > .05:
                raise ValueError((key, value, actual))
        elif actual != value:
            raise ValueError((key, value, actual))
    prefix = rate // 2
    y = plugin(np.pad(x, ((prefix, 0), (0, 0))).T, rate, reset=True).T[prefix:]
    if y.shape != x.shape or not np.isfinite(y).all():
        raise ValueError('Invalid reference render')
    mode = knee.strip().lower()
    path = a.out / (mode + '.wav')
    wavfile.write(path, rate, y.astype(np.float32))
    transfer = []
    for i, frequency in enumerate(frequencies):
        begin = i * segment + gap + dwell - rate // 4
        end = (i + 1) * segment
        basis = np.stack([np.sin(2 * np.pi * frequency * t[-rate // 4:]),
                          np.cos(2 * np.pi * frequency * t[-rate // 4:])], axis=1)
        coefficient = np.linalg.lstsq(basis, y[begin:end, 0], rcond=None)[0]
        transfer.append({'frequency': float(frequency),
                         'gain_db': float(20 * np.log10(np.linalg.norm(coefficient) / .5)),
                         'phase_degrees': float(np.arctan2(coefficient[1], coefficient[0]) * 180 / np.pi)})
    report['cases'][mode] = {'settings': controls, 'transfer': transfer, 'reference_sha256': digest(path)}
    print('Captured', mode, len(transfer), flush=True)
(a.out / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
