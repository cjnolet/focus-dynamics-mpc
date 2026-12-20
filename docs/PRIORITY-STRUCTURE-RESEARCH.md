# Priority shelf measurements

New steady IDX captures support resonant shelf magnitude curves as a better Priority model. The bounded shelves candidate leaves every Bell sample unchanged. It remains an approximation: the original strict gate still passes 42 and fails 206 of 248 comparisons.

The new training grid contains 608 observations: 16 frequencies from 40 Hz to 16 kHz, peak levels of −18 and −6 dB, thirteen neutral/Priority/Tilt configurations, and six additional neutral Hard thresholds. Each grid lasts 40 seconds and uses a fresh reference instance with half a second of silence, one second per tone and quarter-second gaps. Analysis uses each tone’s final 0.4 seconds. Six independently initialized single-tone checks agree with grid tails to relative RMS ≤ 6.7e−7. Full physical control readbacks and input/reference hashes remain in the manifest.

A constant gain before a linear per-band detector is algebraically equivalent to shifting that band’s threshold. Moving that constant alone cannot resolve steady response errors. The measured shelves show approximately 0.6 dB overshoot on either side of a 12 dB shelf, which a logistic shape cannot represent. A resonant shelf magnitude with Q = 1 and corner `PriorityFrequency / sqrt(2)` reproduces this feature. Its amplitude normalization uses bands 2–17. This is an empirical model, not a claim about the reference implementation. It changes detector frequency weighting while retaining the existing real-valued spectral synthesis and declared latency.

The full-family experiment also replaced Bell with a peaking magnitude profile. Its overall scores improved, but alternate-frequency Bell cases regressed, including all four Bell4k clips in the original procedural set. That Bell change is deferred. The shelves candidate preserves the complete 0.2.3 Bell calculation and normalizer; 388 checked Bell renders are bit-identical.

| Comparison with matched silent pre-roll | 0.2.3 | Shelves candidate | Individual regressions |
|---|---:|---:|---:|
| Original 208 active clips | 0.05107546 | 0.04776280 | 10/248 total |
| 108 frequency probes | 0.07283733 | 0.06637880 | 6/108 |
| 80 additional controls | 0.06866572 | 0.06785936 | 3/80 |
| 32 simultaneous-control clips | 0.07762041 | 0.07238777 | 8/32 |
| 32 new shelf mixtures captured after freeze | 0.06477630 | 0.05024275 | 6/32 |

Every setting/rate group average improves or remains unchanged in the first four suites. In the new shelf mixtures, six of eight group averages improve; two reciprocal Hard groups increase from 0.0458271 to 0.0466038, about 1.7%. The numbers are arithmetic means of waveform residual RMS divided by reference RMS, not perceptual similarity percentages. The first four suites influenced component selection, though no coefficient was refitted against them. The new shelf mixtures were captured after freeze and did not inform coefficients or component selection. All 99 control invariants pass, including fixed Tilt and reciprocal shelves with simultaneous Tilt. Core allocation/control/reset/block checks and multi-rate ASan/UBSan checks pass.

Reference WAVs stay local under ignored `measurements/priority-structural-20261215/grid`. Portable reproduction after placing the companion scripts in `scripts/`:

```sh
python scripts/capture_priority_grid.py --root measurements/priority-grid-new
python scripts/analyze_priority_grid.py --root measurements/priority-structural-20261215/grid --exe build/focus_render --report measurements/priority-grid-report.json
```

The numerical summaries preserve exact source, renderer, manifest and capture-script hashes. The full Bell experiment remains research. The proposed change preserves control IDs, defaults, ranges, manufacturer, UID and latency.
