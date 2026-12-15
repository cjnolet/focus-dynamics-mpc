"""Check the actual desktop wrapper against the renderer and saved host state."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from pedalboard import load_plugin
from scipy.signal import resample_poly
from compare import AUDIO_KEYS, DEFAULTS, SR, candidate, read, settings

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--plugin', type=Path, required=True)
parser.add_argument('--exe', default='build/focus_render')
parser.add_argument('--rates',type=int,nargs='+',default=[44100,48000,96000])
parser.add_argument('--inputs', type=Path, default=Path('measurements/input'))
args = parser.parse_args()
results = []
for controls in [DEFAULTS, settings(Path('tools/settings/idx-soft-threshold24.json')),
                 settings(Path('tools/settings/idx-hard24.json')),
                 DEFAULTS | {'threshold': -24., 'auto_gain': 'Manual ', 'priority': 6.,
                             'priority_freq': 400., 'priority_type': 'Hi-Shelf ', 'tilt': -3., 'mix': 75.},
                 DEFAULTS | {'threshold': -24., 'auto_gain': 'Manual ',
                             'priority_on_off': 'Off ', 'tilt': 12.},
                 DEFAULTS | {'bypass': True, 'output': 24.},
                 DEFAULTS | {'auto_gain': 'Manual ', 'output': 24.}]:
    for rate in args.rates:
        for probe in ['noise.wav', 'step_500.wav', 'stereo.wav']:
            plugin = load_plugin(str(args.plugin.resolve()))
            if set(plugin.parameters) != AUDIO_KEYS:
                raise AssertionError((set(plugin.parameters), AUDIO_KEYS))
            for key, value in controls.items():
                setattr(plugin, key, value)
                actual = getattr(plugin, key)
                if isinstance(value, (float, int)) and not isinstance(value, bool):
                    assert abs(actual - value) < .05, (key, actual, value)
                else:
                    assert actual == value, (key, actual, value)
            state = plugin.raw_state
            plugin.threshold = -6
            plugin.raw_state = state
            assert abs(plugin.threshold - controls['threshold']) < .05
            x = read(args.inputs / probe)
            if rate != SR:
                divisor=math.gcd(rate,SR)
                x=resample_poly(x,rate//divisor,SR//divisor).astype(np.float32)
            actual = plugin(x.T, rate, reset=True).T
            assert plugin.reported_latency_samples == (1343 if rate<=48000 else 2687)
            expected = candidate(args.exe, x, controls, sample_rate=rate)
            error = float(np.max(np.abs(actual - expected)))
            if error > 1e-5:
                raise AssertionError(('VST3/core mismatch', probe, error))
            results.append({'probe': probe, 'rate': rate, 'threshold': controls['threshold'],
                            'knee': controls['knee'], 'max_absolute_error': error})
print(json.dumps({'status': 'PASS', 'state_restore': 'PASS', 'parameter_keys': 'PASS',
                  'renders': results}, indent=2))
