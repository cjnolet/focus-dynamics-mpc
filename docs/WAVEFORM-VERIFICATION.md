# IDX waveform verification baseline, 0.2.1

This is the 0.2.1 baseline. See [the current engine report](SPECTRAL-ENGINE.md) for current results.

**Focus is not sonically identical to the tested Waves IDX component.** The expanded suite rejects waveform equivalence in **208 of 248** comparisons. The **40 passing comparisons** are reset, bypass and fully dry cases. No listening test or physical MPC test was performed.

## Method

The installed Waves V15.5 stereo IDX component was captured at 44.1, 48 and 96 kHz. Each probe used a fresh plugin instance, exact settings readback and 0.5 seconds of silent pre-roll to settle parameter ramps. Independent-instance reference repeats were bit-identical. Reusing an instance during exploratory tests left bypass startup artifacts, so those exploratory captures were excluded.

The 31 setting/rate combinations include thresholds, Hard/Soft knee, speeds 1/10/100/400 ms, Auto Gain, output gain/ceiling, Mix, Bypass, both Tilt signs, all three priority shapes at positive/negative gains and Priority Frequency changes. Eight probes cover five steady tones, stepped noise, asymmetric stereo and a synthesized drum/bass/chord bus. The synthesized bus is not recorded music or a perceptual listening validation.

The strict waveform gate requires residual RMS below -80 dB relative to reference RMS and peak sample error at most 0.0001. Spectral error, 10 ms envelopes, steady gain, phase and harmonic distortion are reported separately. A failure disproves waveform equivalence at these tolerances; passing a finite suite would not prove universal or perceptual identity. The CLI returns **1** when any waveform gate fails.

Reference host latency compensation was retained, with zero measured residual lag on noise. Reported IDX latency is 1343 samples at 44.1/48 kHz and 2687 at 96 kHz. Waveform comparisons do not silently align away phase differences or normalize gain.

## DSP corrections

- Priority Off now gates the shaped priority band while leaving Tilt active, matching the measured control interaction. A regression test protects it.
- Priority shaping now normalizes its energy across analysis bands. Opposite shelf shapes with opposite gain signs produce equivalent threshold curves, consistent with reference captures. This remains an approximate DSP model, not an assertion about Waves' implementation.
- Across six tested priority modes and eight probes, mean absolute RMS gain error fell from **3.88 to 2.10 dB**. Each mode improved this gain metric. The high-shelf -12 dB mode's mean relative waveform error worsened slightly, from 0.55957 to 0.58175; the other five modes improved that metric. This tradeoff is retained in the numerical report.

These corrections do not establish sonic identity. The main matrix still contains phase differences around 45 degrees and substantial gain/envelope/harmonic differences. The causal 24-band bank's response varies with attenuation; fitting a few scalar coefficients cannot remove that frequency- and time-dependent phase difference. Filter-bank architecture, detector/knee behavior, priority curves and limiting require further work.

## Reproduce

After building `focus_render` and installing the comparison requirements:
```sh
python scripts/verify_reference.py capture --root measurements/waveform-full
python scripts/verify_reference.py analyze --root measurements/waveform-full
python -m unittest discover -s tests -p test_reference_metrics.py
```

Capture requires the installed, licensed Waves shell and its support services. The script can select settings using `--cases` and sample rates using `--rates`. This session captured the main and additional control cases in two batches to preserve completed captures; the summary links both reports. Reference WAVs remain local and ignored by Git. Reports include input/reference hashes, manifest hashes, source and renderer hashes, exact controls and sample rates.

[Summary and per-mode tradeoffs](measurements/2026-12-15-verification-summary.json), [main waveform results](measurements/2026-12-15-waveform-verification.json), and [additional frequency/Tilt/ceiling results](measurements/2026-12-15-extra-control-verification.json) are committed as numerical evidence. Host/control/state tests are separate from the failed equivalence tests.

The verification work is isolated from concurrent UI development. It retains the existing audio parameter IDs/order and native UID; it does not include the other chat's unfinished graph or naming edits.
