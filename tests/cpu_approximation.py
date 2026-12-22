"""Focus-owned bounded-error screen of opt-in versus normal DSP; no vendor/media needed."""
import argparse
from pathlib import Path
import platform
import subprocess
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, write_json
from dsp_lab.signals import normal_noise, time_axis, tone
from dsp_lab.waveform import compare
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    flags = ['-std=c++17', '-O3', '-fno-fast-math', '-ffp-contract=off']
    if platform.system() == 'Darwin':
        sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
        flags += ['-isystem', sdk+'/usr/include/c++/v1']
    records, builds = [], []
    with audio_workspace() as scratch:
        programs = []
        for enabled in (0, 1):
            binary = scratch/('approximate' if enabled else 'normal')
            argv = ['c++', *flags, '-DFOCUS_APPROXIMATE_CPU='+str(enabled),
                    '-I'+str(ROOT/'include'), '-I'+str(get_include()),
                    str(ROOT/'tests/cpu_approximation_render.cpp'), '-o', str(binary)]
            built = subprocess.run(argv, check=True, capture_output=True, text=True)
            programs.append(binary)
            builds.append({'argv': argv, 'diagnostics': built.stderr, 'sha256': sha256(binary)})
        for j, rate in enumerate((44100, 48000, 96000, 192000)):
            t = time_axis(rate, int(rate*.7))
            noise = normal_noise(.08, (len(t), 2), seed=682+j)
            x = (noise+np.stack([tone(t, 43, .26)+tone(t, 7041, .12),
                                tone(t, 83, .22)+.15*np.cos(2*np.pi*1341*t)], axis=1)).astype(np.float32)
            x[111] *= 5
            end = len(x)
            x = np.concatenate([x, np.zeros((rate, 2), np.float32)])
            for i in range(5):
                k = j*5+i
                p = [0, -48 if k%4 else -24, int(k%3 == 0), 0,
                     (1, 10, 400)[k%3], k%2, (-18, 18, -12, 12, 0)[k%5],
                     (-12, 12, 0)[k%3], 100,
                     (20, 35, 50, 200, 895, 1000, 8000, 16000, 20000)[k%9],
                     k%3, 1, int(i == 4)]
                block = (1, 37, 128, 511, 128)[i]
                a, b = [render_float32([binary, rate, block, *p], x) for binary in programs]
                windows = {}
                for name, start, stop in (('full', 0, len(x)), ('active', 0, end), ('tail', end, len(x))):
                    aa, bb = a[start:stop].astype(np.float64), b[start:stop].astype(np.float64)
                    ref, err = float(rms(aa, dtype=np.float64)), float(rms(bb-aa, dtype=np.float64))
                    rr = err/ref if ref else (0. if err == 0. else float('inf'))
                    peak = float(np.max(np.abs(bb-aa)))
                    level = compare(aa, bb, rate)['level_delta_db']
                    passed = (err <= 1e-7 and peak <= 1e-6) if ref < 1e-6 else (
                        rr <= .001 and peak <= .001 and abs(level) <= .05)
                    windows[name] = dict(reference_rms=ref, absolute_rms=err,
                        relative_rms=rr if np.isfinite(rr) else 'infinity', peak_error=peak,
                        level_delta_db=level, approximate_gate=bool(passed),
                        strict_gate=bool(rr <= 1e-4 and peak <= 1e-4))
                records.append(dict(rate=rate, block=block, controls=p, windows=windows))
    passed = all(m['approximate_gate'] for r in records for m in r['windows'].values())
    write_json(args.output, {'scope': __doc__, 'offset_samples': 0, 'fitting': False,
        'generated_audio_files_retained': False, 'builds': builds, 'cases': records,
        'approximate_gate_pass': passed,
        'strict_failures': sum(not m['strict_gate'] for r in records for m in r['windows'].values())})
    print(len(records), 'procedural cases; approximate gate', passed)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
