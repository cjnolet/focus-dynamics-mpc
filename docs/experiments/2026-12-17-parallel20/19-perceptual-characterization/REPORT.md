# Private perceptual-error characterization

Complete descriptive study of unchanged current-main `14090be` / core `b95a63a…` against cached installed IDX Live references. All 224 cases are already-seen **development** data. This study makes no audibility, inaudibility, listening, ABX, identity or candidate-acceptance claim. No DSP/native/production edits or reference queries occurred.

The pre-output method/input/player freeze (`METHOD-INPUT-PLAYER-FREEZE.json`; local artifact omitted) fixes the exact A-frequency equation, ten base-10 octave bands plus DC/low and high tails, full-record Parseval normalization, 10 ms window boundaries and eight player witnesses. Its SHA-256 is `bc5cb7af242ebc9bffffcdaef7d723f62d6f0d31aee54fcfbda46d966d865684`. No alignment, normalization, level/phase/time fit, resampling, clipping removal or sample omission was used.

All 224 full and 4,259 original named ABS/RR/peak/reference/zero/strict records were independently recomputed **exactly equal** to the canonical baseline. All 4,483 original scalar records, controls, bounds and clipping counts remain in ALL224-DESCRIPTORS.json (`ALL224-DESCRIPTORS.json`; local artifact omitted). That private file additionally retains all fixed octave energies, 56,817 consecutive short-window records and 642 original control-start windows. The 113 original zero-energy records and 738 zero-reference short windows remain explicit.

| Fixed witness | Original stereo ABS RMS | Original stereo RR | Peak error | A-weighted RR | Maximum 10 ms ABS RMS |
| --- | ---: | ---: | ---: | ---: | ---: |
| q2 | 0.6674747 | 12.14334 | 1.332599 | 3.107379 | 0.9980146 |
| case08 | 0.1066383 | 0.1571301 | 1.98 | 0.1298343 | 0.6483311 |
| guard44 | 0.001057526 | 0.01824411 | 0.003471593 | 0.01798961 | 0.001474477 |
| Soft96 manual | 0.04909554 | 3.593031 | 1.002782 | 32.87523 | 0.6404453 |
| Hard48 manual | 0.0003835722 | 0.02732629 | 0.03241351 | 0.02773756 | 0.006635871 |
| near unity | 0.0006062208 | 0.006479789 | 0.007645242 | 0.006480051 | 0.005257448 |
| neutral | 1.418882e-09 | 2.568456e-06 | 2.235174e-07 | 3.0154e-06 | 1.15848e-08 |
| bypass | 6.135254e-12 | 1.1106e-08 | 1.457622e-09 | 9.926979e-09 | 5.487479e-11 |

A-weighting changes the spectral contribution of error and reference together; its RR can rise or fall. For example, q2 has 74.61% of raw error energy in 44.67–89.13 Hz, while Hard48 manual has 99.20% above 22,387 Hz. Soft96 manual’s weighted reference RMS is only 0.0010494, contributing to its large weighted ratio. These are measured energy distributions, not judgments about masking, audibility or listening relevance. DFT boundary leakage is retained. The A-frequency response is a fixed spectral descriptor, not an IEC sound-level instrument or temporal perceptual model.

Original stereo playback and the mixed MID/SIDE source levels must be distinguished from the normalized SIDE diagnostic. The latter divides raw S=(L−R)/2 by the original side amplitude. In guard44, amplitude 0.03125 magnifies SIDE ABS and peak by 32: raw SIDE ABS 6.39394e−6 and peak 0.000469959 become normalized diagnostic ABS 0.000204606 and peak 0.0150387, while RR remains 0.0219290. Original stereo ABS is0.00105753 and raw MID ABS 0.00105751. This diagnostic magnification is not a psychoacoustic result. No normalized SIDE or boosted residual is provided for playback.

The complete unmodified-stereo float32 private comparator is private-player/index-v2.html (`private-player/index-v2.html`; local artifact omitted); serve this directory only on 127.0.0.1 as described in its private README (`private-player/README-PRIVATE.md`; local artifact omitted). Sixteen WAVs retain all frames, native sample rates and uint32-identical float payloads. Export and playback gain are 1.0 for every A/B/X; use device volume. Labels and X assignments use the predeclared deterministic SHA-256 seed. The separate private key reveals identities. File inspection can reveal the mapping, so this is an informal blind comparator and not a controlled ABX experiment.

The original player/template remains pinned. A separately frozen engineering addendum (`PLAYER-ENGINEERING-ADDENDUM-FREEZE.json`; local artifact omitted) adds only stale-decode cancellation when switching cases during loading; no method, media, selection, gain or label changes. Node control tests pass same-position switching, fixed X mapping and stale-load isolation. Apple afinfo parses every float WAV, and an independent full-complex-FFT/logarithmic A-weight computation agrees on all eight fixed witnesses within 5.94e−15 mean-square units. Every case passes octave power conservation and complete short-window coverage; maximum Parseval roundoff is 3.33e−16. Synthetic DC/Nyquist/1kHz/odd-length/silence checks pass. Browser/device audio playback has not been tested and may resample at output.

An initial engineering audit’s exact-zero constant-DC FFT assertion and a mock asynchronous-fetch timing assertion failed; [AUDIT-ATTEMPT1.json](AUDIT-ATTEMPT1.json) retains them and the first audit sources. Only those engineering expectations were corrected, leaving the frozen method and all descriptor/media outputs unchanged. DC numerical leakage is bounded instead of being reclassified as exact zero.

[SUMMARY.json](SUMMARY.json) is the scalar result; [ENGINEERING-AUDIT.json](ENGINEERING-AUDIT.json) and [PLAYER-CONTROL-AUDIT.json](PLAYER-CONTROL-AUDIT.json) record artifact verification. Final hashes are in FINAL-OUTPUT-PINS.json and FINAL-SEAL.json. Private WAVs, references, dense arrays, source archives, binaries, absolute-path freezes and keys must remain excluded from public reports. No listening or ABX was performed.
