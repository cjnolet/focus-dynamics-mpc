# W009 — input-amplitude edge direction

The registered directional-asymmetry hypothesis is **not supported by its frozen gate**. Across the three Hard/fast rate analogues, rising edges carry about 148 times the first-100-ms waveform-error energy of falling edges, but they also carry about 57 times the reference-output energy. Reference-normalized relative RMS differs by only 1.606–1.610 times, below the prospectively required factor of two. The large raw-energy contrast must not be described as an isolated attack/release defect.

| Rate | Full RR | Rising 100-ms RR | Falling 100-ms RR | Rising/falling RR | Rising/falling error energy |
| --- | ---: | ---: | ---: | ---: | ---: |
| 44.1 kHz | 0.319725 | 0.436806 | 0.271927 | 1.606337 | 147.629099 |
| 48 kHz | 0.319772 | 0.436853 | 0.271856 | 1.606931 | 147.762091 |
| 96 kHz | 0.320159 | 0.437339 | 0.271673 | 1.609800 | 148.433731 |

Each direction has three edges and exactly 15% of each full stream's frames. Rising windows contain 91.578–91.599% of full error energy and 49.064–49.089% of reference energy. Falling windows contain 0.617–0.620% of full error energy and 0.857–0.858% of reference energy. The normalized RR contrast varies by only 0.216% between rate extrema; the error-energy contrast varies by 0.545%. These are three sampled-rate analogues of one multitone program, not three independent programs.

The five fixed bins locate the raw error concentration without fitting or aligning outputs. The following values use the 48-kHz analogue; every per-edge and pooled bin for all rates remains in `RESULT.json`.

| Time after edge | Rising RR | Falling RR | Rising share of full error | Falling share of full error |
| --- | ---: | ---: | ---: | ---: |
| 0–20 ms | 0.185589 | 0.221093 | 5.7521% | 0.1949% |
| 20–40 ms | 0.605962 | 0.145597 | 52.3524% | 0.0183% |
| 40–60 ms | 0.582688 | 0.561841 | 29.9680% | 0.2508% |
| 60–80 ms | 0.241623 | 0.347916 | 2.3048% | 0.1427% |
| 80–100 ms | 0.168083 | 0.091512 | 1.2022% | 0.0131% |

Direction does not uniformly order normalized error in each bin. At 48 kHz, the rising 0.95-second edge (envelope 0.2→1.7) contributes 69.3410% of full error; the 0.2-second onset (0→1) contributes 18.2033%; the 1.6-second onset (0→0.7) contributes 4.0352%. The three falling edges contribute 0.4767%, 0.1060% and 0.0371%. The falling 1.9-second edge has RR 0.452374 despite its very small full-stream energy share. This is why energy and reference normalization are both retained.

The original generator was inspected before analysis. Its exact amplitude-envelope changes are rising at 0.2, 0.95 and 1.6 seconds and falling at 0.65, 1.25 and 1.9 seconds. `PLAN-FREEZE.json` seals their exact frames at each rate, five half-open 20-ms bins per edge, the original W003 interior windows, equations, the material-asymmetry gate, source/data/order and 34 dependency pins before scientific execution. The same frozen gate requires the same direction to have both at least twice the error energy and twice the normalized RR at every rate; it was not relaxed after the result. The source input reconstructs bit-exactly for all three cases.

Coverage is complete for the registered panel: 376,200 original stereo frames, all 18 edges, 90 individual edge-bin records, pooled direction/bin metrics, fixed interiors, the transition complement and every original named window. Full-stream metrics reproduce the accepted E056 records. No clipping occurs under either the 0.989999 or legacy 0.99 convention. Full streams and all complement samples remain scored. The fixed interiors still have RR 0.127212–0.127326, so the concentration does not establish identity outside transitions.

Engineering passes. A known piecewise-constant reference/error envelope verifies rising RR 0.2, falling RR 0.1, a 16-fold error-energy contrast, fourfold reference-energy contrast, bin counts and zero-reference flags. A separate same-worker scalar implementation with `math.fsum` checks 159 metric records, exact interval counts, disjointness, full-energy partitions, clipping counts and another known-envelope construction. Maximum RR difference is 2.22e−16, peak difference is zero and maximum energy difference is 1.14e−13. These checks establish reducer consistency, not an independent-person scientific review.

The result narrows a useful model discriminator: the biggest development mismatch occurs 20–60 ms after the larger rising level change, while normalized direction alone does not meet the registered material-asymmetry gate. Edge direction remains confounded with level jump, preceding envelope state, carrier phase, silence and filter/detector history. Temporal evidence cannot uniquely distinguish detector timing, synthesis memory or an incorrect level law. A subsequent controlled experiment must prospectively vary those factors rather than treating this diagnostic as a fitted model.

This worker changes no DSP, executes no core render or plugin, writes no audio and creates no candidate. It uses previously seen development references. The scientific gate fails cleanly; setup and coverage pass. There is no promotion, fresh acceptance, listening or audible-identity claim.
