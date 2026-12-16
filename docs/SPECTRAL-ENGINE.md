# Spectral engine 0.2.4

This spectral algorithm is retained in the [0.3.0 gain-control preview](GAIN-CONTROLS-0.3.0.md), which corrects wet gain, Mix and automation without replacing the filterbank.

FOCUS remains an approximation of the installed Waves IDX Intelligent Dynamics Stereo. With identical silent initialization, mean relative waveform RMS error across the original 208 active clips is **0.04776**, down from **0.05108 in 0.2.3** and **0.13176 in 0.2.2**. This is **6.5% lower than 0.2.3 and 63.8% lower than 0.2.2**, not a perceptual similarity percentage. The strict gate still **fails 206 of 248 comparisons**; sonic identity is not established.

## Accepted change: Priority shelves

Fresh steady grids support a resonant EQ magnitude model for Low-Shelf and High-Shelf Priority. The old smooth logistic profile could not express the reference’s approximately 0.6 dB overshoot around a 12 dB shelf. The new model uses Q=1, a corner at Priority Frequency divided by sqrt(2), and amplitude normalization over the upper 16 analysis bands. These are internal empirical coefficients; public knob names, physical units, ranges and defaults remain unchanged.

Bell retains its 0.2.3 calculation: all **388 checked Bell renders are bit-identical**. Tilt still pivots at 1 kHz independently of Priority Frequency. All 99 control invariants pass, including reciprocal shelves with simultaneous Tilt. The limiter, detector timing, windows, parameter order/IDs and latency are unchanged by this version.

The training grid has 608 steady observations across frequencies, levels, shapes and neutral thresholds. Six fresh isolated-tone checks agree with grid tails within 6.7e-7 relative RMS. A broader Bell+shelf experiment improved overall scores but regressed alternate-frequency Bell cases; that Bell change was deferred. Existing validation informed choosing shelves only, with no further coefficient fitting. The [research note](PRIORITY-STRUCTURE-RESEARCH.md) records the model and provenance.

## Validation and regressions

| Matched initialization | 0.2.3 mean relative error | 0.2.4 mean relative error |
|---|---:|---:|
| Original 208 active clips | 0.05108 | 0.04776 |
| 108 frequency probes | 0.07284 | 0.06638 |
| 80 additional controls | 0.06867 | 0.06786 |
| 32 simultaneous controls | 0.07762 | 0.07239 |
| Original 32 procedural mixtures, 48 kHz | 0.06980 | 0.06732 |
| Second 32 procedural mixtures, 44.1 kHz | 0.08135 | 0.07961 |
| New 32 shelf-setting comparisons | 0.06478 | 0.05024 |

All setting/rate averages in the original and saved control suites improve or remain unchanged. Against 0.2.3, 22 original active clips improve, ten regress and 176 remain unchanged under the report tolerance. No individual clip in either earlier procedural set regresses; their Bell and neutral settings remain unchanged.

The final shelf set was captured only after the shelves-only model was frozen. Four new six-second procedural signals use a new noise seed, 111 bpm and notes transposed +2, at eight shelf settings. Mean error falls 22.4%. Six individual comparisons regress; six setting averages improve and two reciprocal equivalent Hard settings regress 1.7% (0.0458271 to 0.0466038). Both versions pass two strict checks in this set; the others fail. These are generated instrument-like probes, not recorded music or a listening test.

Every comparison and regression is retained. Passing host tests or lowering mean error does not establish universal or perceptual identity.

## Builds and remaining work

Native, ARM32 and ARM64 builds validate. Both CTest targets, all 20 native host checks, ASan/UBSan, allocation guards and multi-rate unity/reset/block checks pass. The actual VST3 matches the core in 63 renders, including saved state, twelve audio parameter keys and reported latency. Desktop CPU is approximately 0.7% of one core at 44.1/48 kHz; actual MPC CPU remains unmeasured.

Manufacturer FreqHeads, native UID FQsg, public controls and Q-Link mappings are preserved. Reported latency remains 1343 samples at 44.1/48 kHz and 2687 at 96 kHz; bypass and dry Mix preserve it. No hardware installation occurred. MPC CPU, delay compensation, UI and project recall need device testing.

Onset dynamics, steady phase/harmonics, the full Bell model and limiter history-dependent release remain unresolved. The half-hop timing and dual-envelope limiter candidates were deferred because broader validation regressed. See [initialization correction](INITIALIZATION-VERIFICATION.md), [transient investigation](TRANSIENT-CONTROL-RESEARCH.md), and [limiter history investigation](LIMITER-HISTORY-RESEARCH.md).

Reference audio and experimental binaries remain local under ignored measurements directories. Source, portable capture/analyze tools and numerical evidence are committed. Start with [the 0.2.4 summary](measurements/2026-12-15-engine-0.2.4-summary.json), [main waveforms](measurements/2026-12-15-waveform-0.2.4-main.json), [extra controls](measurements/2026-12-15-waveform-0.2.4-extra.json), [new shelf comparisons](measurements/2026-12-15-shelf-mixtures-0.2.4.json), [final invariants and equality proof](measurements/2026-12-15-final-shelves-review.json), and [build/package hashes](measurements/2026-12-15-build-0.2.4.json). Historical [0.2.3](SPECTRAL-ENGINE-0.2.3.md) and [0.2.2](SPECTRAL-ENGINE-0.2.2.md) reports remain available.
