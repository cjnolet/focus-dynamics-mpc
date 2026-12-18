# Causal quadrature detector experiments E071–E075

**All five fixed hypotheses are rejected.** Every model passes implementation engineering but increases case08 clipping and worsens the eight-stream absolute/relative-error means versus the stronger E056 foundation. No source is promoted.

All five preserve the original16 analysis bands and attack/release coefficients, using the exact E056 shelf correction. E071–E074 add a detector-only first-order allpass companion, at90degrees to each original band center; their circular, two-phase rectified, Chebyshev and four-phase rectified observables differ. E075 uses the exact band-center two-sample sinusoidal quadrature identity. All five normalize ideal sinusoid period-average to the original mean absolute amplitude2A/pi. DC, noise and transient behavior can differ and was tested without retuning.

| ID | Observable | Strict losses | Material originals + prefix aliases | Case08 clipping |
|---|---|---:|---:|---:|
| E071 | Circular analytic-amplitude observable | 1 | 328 + 2 | 1273 → 2092 |
| E072 | Two-phase rectified quadrature observable | 0 | 15 + 1 | 1273 → 1927 |
| E073 | Chebyshev quadrature observable | 1 | 388 + 2 | 1273 → 2040 |
| E074 | Four-phase rectified quadrature observable | 1 | 337 + 2 | 1273 → 2084 |
| E075 | Band-center two-sample sinusoidal amplitude observable | 1 | 390 + 1 | 1273 → 2626 |

Counts retain all original aliases and overlapping windows; the two supplemental prefixes are repeated physical intervals, not independent failures. Each candidate runs8 full streams and511 original named windows, plus both prefixes and both11-second no-Quick-Match fixtures. All gates compare to actual main predictions, separately from E056 diagnostics. No candidate qualifies for full224, so the required nested224 means and fresh/native acceptance remain untested.

Two-phase E072 preserves all baseline strict passes and has the fewest material regressions, but its case08 first480 relative error rises .036800200075→.042581174715 and unexpected clipping rises1,273→1,927. E075 improves that isolated first480 error to .023240307060, while its full-stream clipping rises to2,626 and it loses a strict match elsewhere. This startup improvement does not override the full-stream failures.

Eight-case relative-RMS means for E056/E071/E072/E073/E074/E075 are .0589373/.0658254/.0589549/.100473/.0723489/.0892387. The large improvement versus main is inherited from E056’s burst correction; none of these detector changes improves on that foundation across the panel. All remove q2’s101,302 unexpected clipped samples through the shared shelf correction and retain long-run wet future/recent power near1.005 (versus main47.15). These results add no Quick Match behavior or audible-identity claim.

Normal and ASan/UBSan engineering passes for every model:375 norm/state rows against a70-digit Decimal implementation;1,310,720 detector-domain samples per build across five sample rates and all16 bands; sinusoid period-average check;72 core block-partition comparisons,72 reset replays and24 onset checks per build. Raw37 also matches raw128 on all eight reference streams. Maximum Decimal norm error is9.10e-13 for the finite-difference model at large observable magnitude, within the prospectively scaled2e-14 tolerance; other models are at or below8.89e-16. E075’s domain peak3,175 shows its off-center/transient amplification, rather than treating sinusoidal exactness as general robustness.

The unchanged E056 shelf’s static/domain/switching evidence is reused by exact source identity and pinned. It is not counted as newly executed. Detector companion history adds no audio FIFO; tested source-relative audio onset and reported API latency remain0. No alignment, resampling, extra priming, fitted gain/time/phase, reference-plugin load or device action occurred.

A separate same-worker saved-array audit recomputes7,825 metric records over120 arrays, both ceiling conventions, zero/undefined flags, all original gate decisions, no-Quick-Match bin powers and source changes. Maximum independent scalar rounding delta is5.85e-12. This is additional audit evidence, not an independent-worker or fresh-reference test.

All five sources, libraries, inputs, order, engineering and sonic gates were frozen before test output. No scientific setup failure, numerical fallback or model retuning occurred. The archive retains the387-parameter native wrapper,15 persistent controls, FreqHeads/FQsg, four programs, statev2/8,944bytes and version505 by source identity. Actual native/ARM/state/UI runtime and CPU acceptance were not rerun for rejected models. Raw media, dense arrays, binaries, source archives and SDK code remain private; the report, own patches and scalar summaries can be reviewed for publication.
