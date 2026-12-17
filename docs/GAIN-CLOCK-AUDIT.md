# Native gain clock audit

Approve the frozen final wet gain/Mix implementation. The native target clock always samples at the last sample of each 2L period; there is no special first-clock phase. L is the existing limiter audio delay. State advances after audio, so its first ramped raw output coefficient appears at 3L.

| Rate | Valid early cases | Stable host buffers | Native model null range |
|---|---:|---|---|
| 44100 | 9 | 64, 512 | -125.08 to -123.56 dB |
| 48000 | 29 | 3, 64, 512 | -107.57 to -107.13 dB |
| 96000 | 10 | 64, 512 | -109.82 to -109.69 dB |

All 48 valid early cases pass the numerical gate; the rejected mixed-phase clock passes only 19. At 48 kHz/buffer 3, outputs are bit-identical for events 0–127 sampled at the tested points, then 128–255, with 256 entering the next class. At 96 kHz those boundaries double.

Three fixed startup sequences confirm latest-target capture: abandoning an initial −12 dB target at sample 63 returns unity (−202.5 dB null), eight changes across the first latches null at −114.86 dB, and replacing the latest target at sample 255 nulls at −123.60 dB.

Two hosting artifacts explain the earlier uncertainty. A first `reset=True` call flushes latency-sized zeros before subsequent streaming calls, shifting the apparent phase from 2L−1 to L. Separately, a first segment shorter than the requested buffer size causes an apparent reprepare/reset on the next call; those 29 captures are excluded and preserved as host-artifact evidence. Use fresh `reset=False` streaming with a stable buffer size, and verify raw dry latency.

The final shared library reproduces all 48 valid references and all three startup sequences. After dirty-state reset, block-512 output is bit-identical to a fresh block-37 render at all three rates. The focused C++ test uses 36 sparse observed ratios, blocks 1/37/512, zero-frame calls, dirty reset and an allocation guard. It passes final headers and fails both the old instantaneous-gain and rejected mixed-phase implementations.

Source review found no blocking state, reset, block, real-time or mathematical issue. Both targets use independent 20 ms double filters; Output and makeup combine into one wet-only gain target. The clock wrap is safe for the supplied power-of-two periods. The 1e−12 settling snap avoids denormal decay. Hard makeup implements the parent-measured law; independent raw references here isolate Manual Output rather than remeasure that law.

Commit `gain_clock_observed.cpp`, the sparse-goldens JSON, this note and the aggregate audit JSON. Raw captures, binaries, source snapshots and scripts remain in the ignored archive. No waveform-complete or gain-complete arrays are included in commit-ready JSON.

Ignored archive: `/Users/cnolet/Documents/New project 2/focus-dynamics-mpc/measurements/gain-clock-audit-v024`

Frozen final source hashes:

- dynamics.hpp: `e59ea3fbf85f0dfd1b19fed7a3c330a93281a27859ae131e8ceda8100d98141c`
- wet_mix.hpp: `d0c28708c1537efe8a80887f1c309a13d210e5f220a94de0d478fc6acd9723b5`
- libfinal.dylib: `36b9a3593e1c11da01dda70680fe41193c5f1ddb1d95d95403e850c42755be2e`
