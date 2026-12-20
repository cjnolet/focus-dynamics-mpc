# Window and FFT-grid correction in 0.4.1

Focus 0.4.1 corrects the analytic synthesis-bank grid and window. It reduces reference error substantially on fresh low-frequency and midrange checks, while preserving the existing controls, state layout, native UID `FQsg`, and reported latency. It does not establish sonic identity with IDX: 202 of the 248 original comparisons still fail the strict sample-error gate, and individual broad-suite regressions remain.

This checkpoint contains the synthesis correction and one shared profile refit. It excludes the private Bell-profile and limiter experiments.

## Analytic synthesis

The bank evaluates its shared profile on the actual N-point FFT grid, rather than a 32N grid later cropped to N taps. For profile index `b = 0…17`:

```text
center[b] = 802.6752321584006 * 2^((b - 9) * 0.5756409933408964)
x[b] = (f / center[b] - center[b] / f) / (2 * 0.2443307242587091)
raw[b] = (1 + x[b]^4)^(-1.660564354626398)
weight[b] = raw[b] / sum(raw)
```

The existing low/high edge extension remains in place. The first three profiles form the lowest processing band, giving sixteen processing bands. Each real N-point inverse FFT retains physical lags `-N/2+1…N/2`, then applies a standard length-N Kaiser window with beta 3:

```text
window(lag) = I0(3 * sqrt(1 - ((2*lag - 1)/(N - 1))^2)) / I0(3)
```

This equals `kaiser(N, 3)` in array order. It changes the preparation window, without moving the physical tap positions or plugin latency. The existing full N-tap convolution support and band merge are preserved. N remains 2048 at 44.1/48 kHz and 4096 at 96 kHz.

All coefficients come from these shared formulas. Source and packages contain no captured impulse responses, per-band correction tables, or reference audio. The eight recovered kernels used to fit the shared profile are disclosed training observations. The C++ formula implementation matches the independent Python implementation within 1.77e-8 maximum absolute tap error across 44.1/48/96 kHz.

## Frozen independent checks

The candidate, source hashes, predictions, and prospective gates were frozen before new reference capture. The final record SHA256 is `6e2f7295e20049ac464016d993ce1da585aa30c30f3119a6b7c062b8574c16b5`; its tested CAPI SHA256 is `5e02325eedd8803c5d7b8a2713da1af8a9d69d46a9c15c6d79ccf6dabc2448f7`.

Fresh inputs used 74/812/3950 Hz MID steps with quadrature SIDE, plus a new bass/noise mixture with seed 2026121601. They ran at 44.1/48/96 kHz with Hard −21 dB / Speed 7 ms and Soft −33 dB / Speed 23 ms. The fixed gates required every rate mean to improve, no loss of a baseline strict-pass case, and no case exceeding both +0.0005 absolute relative RMS error and +10% proportional error. Every regression and signal/control/rate group was retained.

An independent ctypes host reproduced every reported fresh relative RMS, dB, and peak metric exactly. It verified all 48 input/reference hashes, exact parameter readbacks, immutable candidate/library/source hashes, and fixed reported latency compensation only: 1343 samples at 44.1/48 kHz and 2687 at 96 kHz. No lag or gain was fitted. The gates were frozen at 13:19:28 UTC; the protocol record followed at 13:19:55; new audio files began at 13:20:01 on 2026-12-16.

| Set | Comparisons | Mean relative RMS, 0.4 → 0.4.1 | Improved / regressed / unchanged | Strict passes, 0.4 → 0.4.1 |
|---|---:|---:|---:|---:|
| Fresh independent inputs | 24 | 0.01211348289219 → 0.000664835398271 | 24 / 0 / 0 | 0 → 0 |
| Earlier disclosed inputs | 24 | 0.01652651320845 → 0.000628384695933 | 22 / 0 / 2 | 2 → 5 |

The fresh mean error falls by 94.5%. Every fresh rate, carrier/signal, and control group improves. No strict pass is lost and no material regression occurs. The earlier set is a disclosed diagnostic, not an independent holdout. Its six 520 Hz cases all improve; their group mean falls from 0.00135489879270 to 0.000582541648917.

The previous trial that changed only 32N to N remains a failed experiment: 17 of its 24 cases improved, five regressed, and two were unchanged. Its 520 Hz group mean worsened, so its frozen all-group gate failed despite its lower overall mean. The standard-window/shared-refit candidate is a distinct freeze tested on new inputs and controls; the earlier trial was not relabeled as passing.

## Broad saved-reference replays

| Saved suite | Cases | Mean relative RMS, 0.4 → 0.4.1 | Regressions | Candidate strict passes |
|---|---:|---:|---:|---:|
| Original suite | 248 | 0.012775780699 → 0.009113198203 | 41 | 46 |
| Procedural music v1 | 32 | 0.015687764966 → 0.008748253223 | 3 | 0 |
| Procedural music v2 | 32 | 0.017949449958 → 0.009194870661 | 3 | 0 |
| Procedural shelf mixtures | 32 | 0.015926408254 → 0.012596308436 | 12 | 2 |

The original suite has 157 improvements, 41 regressions, and 50 unchanged comparisons. Unresolved Tilt behavior remains a major source of error; Priority and shelf cases also regress. The largest original increase is a Tilt/60 Hz comparison, from 0.06985398446 to 0.08223364139 relative RMS. No strict passes are lost in the broad replays. Only 46/248 original comparisons pass the strict gate, leaving 202 failures. Lower means must be read alongside these regressions and failures.

The strict gate requires both relative RMS error and maximum absolute sample error to be at most 1e-4. These are CAPI/reference results for the frozen synthesis candidate. The final CMake core is bit-identical to the frozen candidate on all 48 new/disclosed streams; its geometry source differs only in comments. Captured audio and kernels remain in ignored local measurement archives; this document contains aggregate observations only.


## Final format validation

All four configured tests pass normally and under ASan/UBSan. Nineteen sparse measured dynamics observations pass, including three new 30 Hz guards across rates. The previous 0.4 core fails all three new guards by 38–73 times their tolerance. Those tolerances protect observed behavior and do not establish sonic identity. LeakSanitizer is unavailable on this macOS platform.

Native/ARM32/ARM64 builds validate with zero errors or warnings. The native host simulator passes 20 checks; desktop average processing is 1.79%, worst block 4.10% at 128 frames/44.1 kHz. These are not MPC CPU measurements. The final native wrapper is bit-identical to the core in 96 automation replays, including state-load/resume resets and both buffer layouts. UID FQsg, FreqHeads identity, parameter IDs/order/ranges/defaults, four programs, state version 2 and 239-byte state are preserved.

The final signed VST3 passes 63 static renders and state/parameter checks. All 31 active/edge/precision streams are bit-identical to the final core; another 21 gain-stage streams differ by at most 2.98e-7, and three buffer-size checks are bit-identical. The active/edge collection has 24 finite strict reference passes and seven failures, versus nine passes in 0.4. Its six broader active/fresh-control cases still fail; the fresh-control mean rises slightly from 0.00837072 to 0.00844761. Gain-stage reference passes remain 18/21, including all nine below-onset Hard cases. These are distinct collections from the original 248 checks.

MPC hardware, CPU/deadlines on the device, project recall with this DSP and recorded-music listening remain unvalidated. No hardware installation or restart occurred. Packages contain only the original implementation and normal plugin payloads.

## Evidence

- [Independent input/chronology/replay audit](measurements/2026-12-16-window-grid-independent-audit.json)
- [Fresh 24 cases](measurements/2026-12-16-standard-window-holdout-results.json), [broad summary](measurements/2026-12-16-standard-broad-summary.json), [static main](measurements/2026-12-16-standard-main.json), [extra controls](measurements/2026-12-16-standard-extra.json)
- [Native wrapper](measurements/2026-12-16-native-automation-0.4.1.json), [active VST3](measurements/2026-12-16-vst3-active-automation-0.4.1.json), [gain-stage VST3](measurements/2026-12-16-vst3-gain-automation-0.4.1.json), [final/frozen core parity](measurements/2026-12-16-final-core-parity-0.4.1.json)
- [Sparse low-band observations](measurements/2026-12-16-lowband-observations.json), [build/package hashes](measurements/2026-12-16-build-0.4.1.json)
