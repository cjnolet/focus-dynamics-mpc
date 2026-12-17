"""Measure plugin signal timing with raw, untrimmed generated audio.

No output shift, fitted alignment, gain fit or compensation is used. Neutral
impulse timing measures fixed I/O delay; an active side impulse also reports
filter phase/peak movement separately. Actual device round-trip is out of scope.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

from core_host import Core, DEFAULTS


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def probe(rate, name):
    if name == 'active_side':
        at = rate + 7
        n = at + rate // 4
        carrier = (.125 * np.sin(2*np.pi*1000*np.arange(n)/rate)).astype(np.float32)
        x = np.stack([carrier, carrier], axis=1)
        amplitude = np.float32(.015625)
        x[at, 0] += amplitude
        x[at, 1] -= amplitude
        p = DEFAULTS | {'threshold': -30., 'auto_gain': 'Manual ', 'priority_on_off': 'Off '}
    else:
        at = 37
        n = max(8192, rate // 4)
        x = np.zeros((n, 2), np.float32)
        amplitude = np.float32(.125)
        x[at] = [amplitude, amplitude]
        p = DEFAULTS | {'auto_gain': 'Manual ', 'bypass': name == 'bypass'}
    return x, p, at, float(amplitude)


def analyze(y, at, amplitude, name):
    signal = (y[:, 0].astype(float)-y[:, 1].astype(float))/(2*amplitude) if name == 'active_side' else y[:, 0].astype(float)/amplitude
    finite = bool(np.isfinite(signal).all())
    hits = np.flatnonzero(abs(signal) > 1e-8)
    peak = int(np.argmax(abs(signal)))
    onset = int(hits[0])-at if len(hits) else None
    return {'finite': finite, 'onset_samples': onset, 'peak_samples': peak-at,
            'peak_normalized_amplitude': float(signal[peak]),
            'pre_input_peak': float(np.max(abs(signal[:at]))) if at else 0.,
            'causal_onset_at_input': onset == 0,
            'neutral_impulse_zero_offset': onset == 0 and peak == at if name != 'active_side' else None,
            'active_peak_interpretation': 'Causal filter phase/shape; not treated as a fixed delay or fitted timing parameter.' if name == 'active_side' else None}


def run(args):
    rows = []
    if args.core is not None:
        for rate in args.rates:
            for name in ['neutral', 'bypass', 'active_side']:
                x, controls, at, amplitude = probe(rate, name)
                previous = None
                for block in args.blocks:
                    with Core(args.core, rate) as core:
                        y = np.concatenate([core.process(x[n:n+block], controls) for n in range(0, len(x), block)])
                        reported = core.latency
                    result = analyze(y, at, amplitude, name)
                    result.update({'backend': 'core', 'rate': rate, 'block': block, 'probe': name,
                                   'reported_latency_samples': reported,
                                   'reported_latency_ms': 1000.*reported/rate,
                                   'matches_first_partition_bit_exactly': bool(np.array_equal(y, previous)) if previous is not None else True})
                    if previous is None:
                        previous = y.copy()
                    rows.append(result)
    if args.plugin is not None:
        from pedalboard import load_plugin
        from vst3_controls import set_controls_precisely
        for rate in args.rates:
            for name in ['neutral', 'bypass', 'active_side']:
                x, controls, at, amplitude = probe(rate, name)
                previous = None
                for block in args.blocks:
                    plugin = load_plugin(str(args.plugin.resolve()))
                    readback = set_controls_precisely(plugin, controls)
                    if readback['issues']:
                        raise ValueError(readback['issues'])
                    # reset=False retains raw timestamps; there is no host compensation.
                    y = plugin(x.T, rate, buffer_size=block, reset=False).T.astype(np.float32)
                    result = analyze(y, at, amplitude, name)
                    reported = int(plugin.reported_latency_samples)
                    result.update({'backend': 'actual_VST3', 'rate': rate, 'block': block, 'probe': name,
                                   'reported_latency_samples': reported,
                                   'reported_latency_ms': 1000.*reported/rate,
                                   'matches_first_partition_bit_exactly': bool(np.array_equal(y, previous)) if previous is not None else True})
                    if previous is None:
                        previous = y.copy()
                    rows.append(result)
    if not rows:
        raise ValueError('Supply --core or --plugin')
    passed = all(r['finite'] and r['reported_latency_samples'] == 0 and r['causal_onset_at_input'] and r['neutral_impulse_zero_offset'] is not False for r in rows)
    report = {'scope': __doc__, 'source_sha256': digest(__file__),
              'core_sha256': digest(args.core) if args.core is not None else None,
              'hardware_round_trip_measured': False, 'output_alignment_or_gain_fit': False,
              'rows': rows, 'zero_fixed_latency_gate_pass': passed,
              'all_partitions_bit_exact': all(r['matches_first_partition_bit_exactly'] for r in rows)}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'measurements': len(rows), 'zero_fixed_latency_gate_pass': passed,
                      'all_partitions_bit_exact': report['all_partitions_bit_exact'],
                      'max_active_peak_samples': max(r['peak_samples'] for r in rows if r['probe'] == 'active_side')}, indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core', type=Path)
    parser.add_argument('--plugin', type=Path)
    parser.add_argument('--rates', type=int, nargs='+', default=[44100,48000,96000,192000])
    parser.add_argument('--blocks', type=int, nargs='+', default=[1,37,128,512])
    parser.add_argument('--report', type=Path, required=True)
    sys.exit(run(parser.parse_args()))
