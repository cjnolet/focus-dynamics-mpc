"""Reproduce a historical Standard-IDX stationary-bank calibration.

This is a calibration approximation. The compiled streaming engine must still be
checked against waveform captures; these errors do not establish sonic identity.
The bundled scalar measurements describe the earlier Standard target, not the
current IDX Live engine. See docs/EXPERIMENTS.md for its historical scope.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--frequency-report', type=Path, default=Path('tests/fixtures/standard-idx/frequency-grid.json'))
parser.add_argument('--level-targets', type=Path, default=Path('tests/fixtures/standard-idx/level-targets.json'))
parser.add_argument('--out', type=Path, default=Path('measurements/spectral-fit.json'))
a = parser.parse_args()
r = json.loads(a.frequency_report.read_text())
levels = json.loads(a.level_targets.read_text())
assert r['rate'] == 48000
frequencies = np.array(r['frequencies'])
f = np.r_[frequencies, [v['frequency'] for v in levels]]
amplitude = np.r_[np.full(len(frequencies), .5), [v['amplitude'] for v in levels]]
nfft, window, bands = 2048, 1280, 18
samples = np.arange(window)
win = .5 - .5 * np.cos(2 * np.pi * samples / window)
t = samples / r['rate']
sine = np.sin(2 * np.pi * f[:, None] * t) * amplitude[:, None] * win
cosine = np.cos(2 * np.pi * f[:, None] * t) * amplitude[:, None] * win
power = (abs(np.fft.rfft(sine, n=nfft)) ** 2 + abs(np.fft.rfft(cosine, n=nfft)) ** 2) / 2
power *= 4 / (1.5 * nfft / window) / win.sum() ** 2
normalized = power / power.sum(axis=1)[:, None]
bins = np.fft.rfftfreq(nfft, 1 / r['rate'])
hard_target = np.array([v['gain_db'] for v in r['cases']['hard']['transfer']])
soft_target = np.r_[[v['gain_db'] for v in r['cases']['soft']['transfer']], [v['gain_db'] for v in levels]]
train = np.arange(len(frequencies)) % 5 != 0


def bank(v):
    first, spacing, width, _, threshold_offset = v
    centers = first * 2 ** (np.arange(bands) * spacing)
    weights = np.exp(-(np.log2(np.maximum(bins, 1)[None, :] / centers[:, None]) / width) ** 2)
    weights[:, 0] = weights[:, 1]
    weights[0, bins < centers[0]] = 1
    weights[-1, bins > centers[-1]] = 1
    energy = power @ weights.T
    return weights, 10 * np.log10(np.maximum(energy, 1e-15)) + 24 - threshold_offset


def synthesize(weights, reduction):
    gain = 10 ** (-reduction / 20)
    field = (gain @ weights) / weights.sum(axis=0)
    return 20 * np.log10((field * normalized).sum(axis=1))


def hard(v):
    weights, excess = bank(v)
    return synthesize(weights, v[3] * np.maximum(excess, 0))


fit = least_squares(lambda v: ((hard(v)[:len(frequencies)] - hard_target)
                              * np.where(frequencies < 150, .5, 1))[train],
                    [22.1, .5758, .25, .808, 1.735],
                    bounds=([18, .56, .1, .5, -6], [26, .60, .5, .99, 6]), max_nfev=100)
weights, excess = bank(fit.x)


def soft(v):
    ratio, shift, width = v
    return synthesize(weights, ratio * width * np.logaddexp(0, (excess + shift) / width))


selection = np.r_[train, np.ones(len(levels), dtype=bool)]
importance = np.r_[np.ones(len(frequencies)), np.full(len(levels), 3)]
soft_fit = least_squares(lambda v: ((soft(v) - soft_target) * importance)[selection],
                         [.8, 0, 9], bounds=([.3, -12, .5], [1.2, 12, 24]), max_nfev=100)
pred = soft(soft_fit.x)
report = {'bank_hard_parameters': fit.x.tolist(), 'soft_parameters': soft_fit.x.tolist(),
          'hard_success': bool(fit.success), 'soft_success': bool(soft_fit.success),
          'soft_diagnostic_frequency_rmse_db': float(np.sqrt(np.mean((pred[:len(frequencies)][~train] - soft_target[:len(frequencies)][~train]) ** 2))),
          'additional_levels_rmse_db': float(np.sqrt(np.mean((pred[len(frequencies):] - soft_target[len(frequencies):]) ** 2))),
          'caveat': 'Stationary approximation and diagnostic split; validate the compiled streaming engine separately.'}
a.out.parent.mkdir(parents=True, exist_ok=True)
a.out.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
