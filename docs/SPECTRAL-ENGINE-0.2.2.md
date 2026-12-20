# Spectral engine 0.2.2

Focus now uses a streaming, phase-preserving spectral bank and a stereo-linked lookahead limiter. It is substantially closer to the installed IDX reference, but it is **not sonically identical**. The strict waveform suite still rejects 208 of 248 comparisons.

## Measured change from 0.2.1

Across 208 active-processing clips, mean relative waveform RMS error fell from **0.4155 to 0.1318**, a **68.3% reduction**. This score averages each clip's residual RMS divided by its reference RMS; it is not a perceptual similarity percentage. All 26 active setting/rate groups improved on average. Of the individual clips, **203 improved and five regressed**.

| 48 kHz setting, eight probes each | 0.2.1 mean relative error | 0.2.2 mean relative error |
|---|---:|---:|
| Soft, threshold -24 dB | 0.2954 | 0.0847 |
| Hard, threshold -24 dB | 0.3023 | 0.1162 |
| Soft, threshold -12 dB | 0.3132 | 0.0507 |
| Output-ceiling test | 0.6169 | 0.0035 |

The five regressions are the Hard 250 Hz probe at all three rates, the 48 kHz 4 kHz probe with Bell priority -12 dB, and the 48 kHz 250 Hz probe with Priority Frequency 250 Hz. They remain in the report. Reset, bypass and dry Mix retain their 40 passing waveform checks. The 208 active clips remain outside the strict equivalence gate.

## Signal path

A Hann analysis window feeds an 18-band log-frequency bank with real spectral gains and weighted overlap-add synthesis. At 44.1/48 kHz, the FFT has 2048 points, the window 1280 samples and the hop 256 samples. Sizes double at 96 kHz. A packed complex FFT carries both real channels with a shared spectral gain, avoiding duplicate transforms without intentional channel mixing.

The bank spacing and response were fitted to 194 frequencies in each knee mode. Hard uses a rectified excess-level curve; Soft uses a smooth softplus curve fitted with 15 additional tone/level measurements. The detector time constant was selected against stepped/noise/stereo/synthesized-bus probes. The numerical frequency/level targets and stationary fitting script are included. These are empirical models, not Waves source or a claim about Waves' internal design. The static fitting approximation does not replace compiled waveform verification.

The limiter uses a linked rolling peak, two convex gain-smoothing windows and a delay. Its approximately -0.1 dBFS ceiling follows the measured installation; the earlier prototype used a hard clamp. The limiter alone reduced mean relative error on the eight ceiling probes from 0.6169 to approximately 0.0035. Transient and interpolation differences remain.

Total reported delay is **1343 samples at 44.1/48 kHz** and **2687 at 96 kHz**, matching the reference's reported latency at those rates. Dry Mix and bypass carry the same delay. The command-line renderer flushes and removes that delay so output PCM retains the input frame count; VST3 hosts use the plugin's reported latency. Native MPC delay compensation still needs hardware confirmation.

## Runtime validation

- Both ARM32 and ARM64 builds pass SDK package validation.
- Native MPC host simulator: 20 passed, no warnings/failures; approximately 0.82% average desktop CPU at 128 frames/44.1 kHz. This is not an MPC CPU measurement.
- Core/MPC adapter parity passes at five sample rates with variable blocks.
- VST3/core equality and state restore pass 63 render comparisons at 44.1/48/96 kHz, including bypass and overdriven output.
- Unit tests protect delay, block partitioning, clipping bounds, stereo isolation and allocation-free processing/reset. Packed/unpacked FFT output differed by at most 0.000000328 in 64 comparisons.

Preparing the engine allocates its plans and buffers. Audio processing and reset do not allocate. Logarithms and exponentials occur per analysis frame, not per sample. Sparse band spans and reciprocal coefficients reduce work. Physical MPC CPU, GUI behavior, real project recall and level-matched music listening remain untested.

## Calibration and evidence

```sh
python scripts/measure_frequency_response.py --out measurements/frequency-grid-new
python scripts/fit_spectral_bank.py
python scripts/verify_reference.py capture --root measurements/waveform-new
python scripts/verify_reference.py analyze --root measurements/waveform-new
```

The frequency capture is a continuous stepped signal with silent gaps and settling intervals, not a fresh instance for every frequency. The fitting split is diagnostic; model selection used available measurements and is not blind statistical validation. Reference WAVs remain local. Only numerical targets/results and hashes are committed.

See [the 0.2.2 summary](measurements/2026-12-15-engine-0.2.2-summary.json), [main waveforms](measurements/2026-12-15-waveform-0.2.2-main.json), [additional controls](measurements/2026-12-15-waveform-0.2.2-extra.json), [frequency grid](measurements/2026-12-15-frequency-grid.json) and [static fit](measurements/2026-12-15-spectral-fit.json).

Next work is the remaining gain/depth errors, Hard low-mid response, priority shapes, detector and harmonic behavior, limiter transients, independent music listening and MPC hardware validation. No equivalence claim is made.
