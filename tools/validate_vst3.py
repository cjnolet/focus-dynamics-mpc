"""Check FOCUS VST3 state, physical controls, zero latency and renderer parity.

The public FOCUS parameter state exposes float values more precisely than knob
labels. Gate requested-to-exposed mappings separately, then compare DSP at the
exposed values. Also retain every original-request comparison. IDX reference
comparisons must keep their original requested settings and do not use this
FOCUS-only state decoder.
"""
import argparse
import json
import math
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from dsp_lab.hosts import load_plugin
from scipy.signal import resample_poly
from vst3_controls import set_controls_precisely
from compare import AUDIO_KEYS, DEFAULTS, SR, candidate, probe as procedural_probe, read, settings


def require(condition, message):
    if not condition:
        raise ValueError(message)


def juce_xml(data):
    require(data[:4] == b'VC2!' and len(data) >= 8, 'Expected own FOCUS JUCE XML state')
    size = struct.unpack('<I', data[4:8])[0]
    require(0 < size <= len(data)-8, 'Invalid own FOCUS state XML length')
    return ET.fromstring(data[8:8+size].decode('utf-8').rstrip('\0'))


def component_bytes(text):
    # JUCE MemoryBlock's public legacy encoding stores little-endian 6-bit
    # groups after a decimal byte count. This decodes only our FOCUS state.
    size, payload = text.split('.', 1)
    size = int(size)
    require(0 < size < 65536, 'Unexpected own FOCUS component state size')
    alphabet = '.ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+'
    accumulator = bits = 0
    result = bytearray()
    for char in payload:
        require(char in alphabet, 'Invalid own FOCUS state encoding')
        accumulator |= alphabet.index(char) << bits
        bits += 6
        while bits >= 8:
            result.append(accumulator & 255)
            accumulator >>= 8
            bits -= 8
    require(len(result) >= size, 'Truncated own FOCUS component state')
    return bytes(result[:size])


def physical_state(plugin):
    outer = juce_xml(plugin.raw_state)
    require(outer.tag == 'VST3PluginState', 'Expected public VST3 state container')
    body = outer.findtext('IComponent')
    require(body is not None, 'Missing public FOCUS component state')
    root = juce_xml(component_bytes(body))
    require(root.tag == 'FocusDynamics', 'This decoder accepts only own FOCUS parameter state')
    raw = {node.attrib['id']: float(node.attrib['value']) for node in root.findall('PARAM')}
    require(set(raw) == AUDIO_KEYS, 'Own FOCUS state parameter inventory changed')
    result = dict(raw)
    choices = {'auto_gain': ['Manual ', 'Auto '], 'knee': ['Hard ', 'Soft '],
               'priority_type': ['Bell ', 'Lo-Shelf ', 'Hi-Shelf '],
               'priority_on_off': ['Off ', 'On ']}
    for key, names in choices.items():
        index = int(raw[key])
        require(index == raw[key] and 0 <= index < len(names), 'Invalid choice state: '+key)
        result[key] = names[index]
    require(raw['bypass'] in [0., 1.], 'Invalid bypass state')
    result['bypass'] = bool(raw['bypass'])
    return result


def mapping_errors(requested, exposed):
    rows = []
    for key, value in requested.items():
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            error = abs(float(exposed[key])-float(value))
            tolerance = max(2e-6, abs(float(value))*5e-7)
            require(error <= tolerance, f'{key} physical mapping error {error} > {tolerance}')
            rows.append({'parameter': key, 'requested': value, 'exposed': exposed[key],
                         'absolute_difference': error, 'allowed_float_roundtrip': tolerance})
        else:
            require(exposed[key] == value, 'Choice/bool physical mapping changed: '+key)
    return rows


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--plugin', type=Path, required=True)
parser.add_argument('--exe', default='build/focus_render')
parser.add_argument('--rates', type=int, nargs='+', default=[44100, 48000, 96000])
parser.add_argument('--inputs', type=Path, help='Optional existing fixtures; default generates each probe in memory')
args = parser.parse_args()
results = []
for controls in [DEFAULTS, settings(Path(__file__).resolve().parent / 'settings/idx-soft-threshold24.json'),
                 settings(Path(__file__).resolve().parent / 'settings/idx-hard24.json'),
                 DEFAULTS | {'threshold': -24., 'auto_gain': 'Manual ', 'priority': 6.,
                             'priority_freq': 400., 'priority_type': 'Hi-Shelf ', 'tilt': -3., 'mix': 75.},
                 DEFAULTS | {'threshold': -24., 'auto_gain': 'Manual ',
                             'priority_on_off': 'Off ', 'tilt': 12.},
                 DEFAULTS | {'bypass': True, 'output': 24.},
                 DEFAULTS | {'auto_gain': 'Manual ', 'output': 24.}]:
    for rate in args.rates:
        for probe in ['noise.wav', 'step_500.wav', 'stereo.wav']:
            plugin = load_plugin(str(args.plugin.resolve()))
            require(set(plugin.parameters) == AUDIO_KEYS, 'VST3 parameter inventory changed')
            readback = set_controls_precisely(plugin, controls)
            require(not readback['issues'], 'Displayed/normalized parameter readback failed')
            saved = plugin.raw_state
            before = physical_state(plugin)
            plugin.threshold = -6
            plugin.raw_state = saved
            exposed = physical_state(plugin)
            require(exposed == before, 'Own parameter state restore changed physical values')
            mappings = mapping_errors(controls, exposed)
            x = read(args.inputs / probe) if args.inputs else procedural_probe(probe.removesuffix('.wav'))
            if rate != SR:
                divisor = math.gcd(rate, SR)
                x = resample_poly(x, rate//divisor, SR//divisor).astype(np.float32)
            actual = plugin(x.T, rate, reset=True).T
            require(plugin.reported_latency_samples == 0, 'Expected zero added plugin latency')
            nominal = candidate(args.exe, x, controls, sample_rate=rate)
            exact = nominal if exposed == controls else candidate(args.exe, x, exposed, sample_rate=rate)
            nominal_error = float(np.max(np.abs(actual-nominal)))
            error = float(np.max(np.abs(actual-exact)))
            require(error <= 1e-5, f'Actual VST3/core mismatch {probe} {rate}: {error}')
            results.append({'probe': probe, 'rate': rate, 'requested_controls': controls,
                            'physical_mappings': mappings, 'reported_latency_samples': 0,
                            'actual_exposed_controls_core_peak_error': error,
                            'original_requested_controls_core_peak_error': nominal_error,
                            'requested_error_exceeds_wrapper_gate': nominal_error > 1e-5})
print(json.dumps({'status': 'PASS', 'state_restore': 'PASS', 'physical_mapping_contract': 'PASS',
                  'renderer_parity_at_exposed_physical_values': 'PASS',
                  'original_requested_comparisons_retained': True,
                  'original_request_comparisons_above_1e_minus5': sum(r['requested_error_exceeds_wrapper_gate'] for r in results),
                  'reference_controls_modified': False, 'renders': results}, indent=2))
