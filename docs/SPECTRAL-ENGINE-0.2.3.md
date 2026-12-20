# Spectral engine 0.2.3

**Measurement follow-up:** [matching silent initialization](INITIALIZATION-VERIFICATION.md) revises the active-suite mean to 0.05108 versus 0.13176 for 0.2.2, a 61.2% reduction. Strict identity still fails 206/248 comparisons. The original figures below are retained as historical results.

Focus is closer to the installed IDX Intelligent Dynamics Stereo reference, but **is not sonically identical**. Across the original 208 active-processing comparisons, mean relative waveform RMS error falls from **0.13177 to 0.05074**, a **61.5% reduction from 0.2.2**. This is an arithmetic mean of residual RMS divided by reference RMS for each clip, not a perceptual similarity percentage.

All 26 setting/rate averages improve or remain unchanged; the unchanged group is the output-ceiling test. Of the active clips, **176 improve, 24 regress and eight remain unchanged** under the report's numerical tolerance. The strict gate passes 42 of 248 comparisons and **fails 206**. Each regression remains in the numerical report.

## Measured changes

| 48 kHz setting, eight probes each | 0.2.2 mean relative error | 0.2.3 mean relative error |
|---|---:|---:|
| Soft, threshold -24 dB | 0.08473 | 0.03878 |
| Hard, threshold -24 dB | 0.11622 | 0.05486 |
| Soft, threshold -12 dB | 0.05075 | 0.01996 |
| Speed 1 | 0.12447 | 0.03608 |
| Speed 100 | 0.12519 | 0.02803 |
| Speed 400 | 0.14513 | 0.02584 |
| Output ceiling | 0.00354 | 0.00354 |

The spectral analysis now uses a full 2048-point Hann-to-the-power-0.75 window and a centered 512-sample synthesis window with per-hop overlap normalization, at 44.1/48 kHz. The hop remains 256. Analysis uses squared normalized band weights, while synthesis blends amplitude weights. Sizes double at 96 kHz. The packed stereo transform retains separate audio channels.

Independent phase probes show the spectral detector responds to coherent stereo mid level. Opposite-polarity stereo therefore remains effectively uncompressed by the spectral stage, as it does in the reference. The detector now smooths band amplitude. Hard and Soft transfer coefficients were refitted to the public plugin's measured responses. A measured bias improves Speed settings below five.

Soft timing includes a frequency term: `seconds = speed * (0.0013 + 0.14 / bandHz)`. This models the slower settling of low bands observed in original Speed sweeps. Hard uses `seconds = speed * 0.0034`. These are fitted approximations, not claims about Waves' implementation. They add no user controls and do not remap public parameter units.

Tilt now has a fixed 1 kHz pivot independent of Priority Frequency. Refitted Priority/Tilt curves preserve reciprocal shelves, including simultaneous Tilt. The 99 invariants pass with maximum sample difference below 9e-8. Separate control suites improve from 0.17238 to 0.07213 (108 tones), 0.20929 to 0.06825 (80 additional controls), and 0.19826 to 0.07716 (32 simultaneous-control clips). The 80-control set partly informed curve fitting; the 108 tones and 32 simultaneous controls were held out from that fit. Individual regressions remain recorded.

## Procedural music validation

Four six-second signals cover drums, bass/pluck, stereo pad and a formant bus, each at eight settings. They are synthesized validation material, not recorded music or a listening test.

| Set | 0.2.2 mean relative error | 0.2.3 mean relative error | Individual regressions |
|---|---:|---:|---:|
| Original 48 kHz, 123 bpm | 0.17385 | 0.06964 | 3/32 |
| New 44.1 kHz, 97 bpm, transposed -3 | 0.17778 | 0.08132 | 8/32 |

All eight setting averages improve in both sets. No clip in either set passes the strict identity gate. The original set was not used for coefficient fitting, but its diagnostic results motivated the later timing investigation. The new set was generated and captured only after final timing coefficients were frozen; it uses a new noise seed and different notes and tempo. Requested reference controls were checked by readback. An incomplete capture with Priority Frequency 600 Hz was excluded because the reference read back 601 Hz; the completed set explicitly uses 1000 Hz in its simultaneous-control case. Original-set parameter readback was not recorded. Do not treat the two sets as identical settings across rates.

## Limiter and latency

The 0.2.2 lookahead limiter remains unchanged. A more accurate isolated-spike prototype fails to generalize to sustained peaks and worsens the worst sample error; it was deferred. [Limiter research](LIMITER-RESEARCH.md) documents the unresolved history-dependent release.

Reported latency remains **1343 samples at 44.1/48 kHz** and **2687 at 96 kHz**, matching the reference at those rates. Dry Mix and bypass preserve that delay. The renderer flushes/removes it; VST3 reports it to its host. MPC delay compensation requires device validation.

## Runtime validation and remaining work

Native, ARM32 and ARM64 builds validate. All 20 native host checks pass with zero warnings; both CTest targets pass. The actual VST3 matches the core across 63 renders, including state recall, all twelve audio control keys and latency. Allocation guards, coherent-mid and fixed-Tilt regressions, reciprocal shelves, multi-rate wet unity, reset and variable-block tests pass. AddressSanitizer and UndefinedBehaviorSanitizer pass. Desktop timing is approximately one percent of one core at 44.1/48 kHz; this does not measure MPC CPU.

Manufacturer FreqHeads, UID FQsg, parameter IDs/order/defaults/ranges, Q-Link mappings and latency are preserved. No device installation occurred. Recorded-music listening, MPC CPU/UI/project recall, dynamic automation, remaining transient/priority errors and the limiter release still need work.

## Evidence and reproduction

Reference WAVs remain local in ignored `measurements/`; no Waves files or audio are committed. Main and extra waveform reports include source, renderer and capture hashes. Portable tools accept the same physical control settings for both processors:

```sh
python scripts/verify_reference.py analyze --root measurements/verification-v2 --report measurements/main-report.json
python scripts/verify_priority_controls.py analyze --root measurements/priority-controls-20261215/independent108 --report measurements/priority-report.json
python scripts/verify_musiclike.py analyze --root measurements/musiclike-holdout-v2 --baseline build/focus_render-0.2.2-baseline --report measurements/music-report.json
```

Capture commands and options are listed by each tool's `--help`; use a new output directory and a licensed installed IDX. The waveform and Priority tools return a failing exit status when their strict gate fails, even when report generation succeeds.

See [current summary](measurements/2026-12-15-engine-0.2.3-summary.json), [main waveforms](measurements/2026-12-15-waveform-0.2.3-main.json), [extra controls](measurements/2026-12-15-waveform-0.2.3-extra.json), [control suites](measurements/2026-12-15-controls-0.2.3-summary.json), [original procedural set](measurements/2026-12-15-musiclike-0.2.3.json), [new procedural set](measurements/2026-12-15-musiclike-v2-0.2.3.json), [timing evidence](measurements/2026-12-15-frequency-timing.json), and [build/package hashes](measurements/2026-12-15-build-0.2.3.json). The [0.2.2 report](SPECTRAL-ENGINE-0.2.2.md) retains historical results.
