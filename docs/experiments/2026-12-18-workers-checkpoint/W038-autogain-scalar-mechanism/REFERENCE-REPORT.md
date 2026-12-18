# W038 reference outcome — inconclusive guard failure

**The frozen formal verdict is `INCONCLUSIVE_GUARD_FAILURE`.** The known-law scalar forward relation has large active departures in both knees/rates, but both 96 kHz prefix peak errors exceed the prospective 1e−6 interpretation guard. No gate is waived and no architecture is identified.

Root captured exactly eight new streams once, after its mandatory cached replay was uint32 exact. All component, exact normalized/readback/inverse-control, finite/full-shape and zero-API-latency acquisition checks passed. This worker made no vendor load or capture call. The original PLAN, source, preparation RESULT/REPORT and original FINAL-PINS remain unchanged; this report and its artifacts are additive results for the same W038 experiment.

| Pair | Full forward RR | Full peak error | Prefix RR | Prefix peak error | Prefix guard |
| --- | ---: | ---: | ---: | ---: | --- |
| Hard 48 kHz | 0.0309157523 | 0.0072511882 | 6.17676e−6 | 7.32020e−7 | Pass |
| Soft 48 kHz | 0.0240610707 | 0.0051331893 | 6.46158e−6 | 7.95349e−7 | Pass |
| Hard 96 kHz | 0.0309649846 | 0.0072874278 | 1.40620e−5 | 1.70060e−6 | Fail |
| Soft 96 kHz | 0.0241010183 | 0.0051843822 | 1.47915e−5 | 1.86730e−6 | Fail |

Each full prediction transforms the same-input Manual reference through the **fixed pre-existing** Threshold/Knee makeup law, actual exposed controls, exact current amplitude table, prescribed 20 ms gain/blend states and partial-Mix algebra. It fits no gain, clock, phase or coefficient. Both 48 kHz pairs pass their prefix/headroom guards and have strong active disagreements. The same broad departures appear descriptively at 96 kHz, but the predeclared classifier requires all interpretation guards and two-rate corroboration. Its stronger prefix peak bound fails there even though every prefix still passes the ordinary RR-and-peak ≤1e−4 score. Reporting that difference explicitly does not relax the stronger bound.

All four full headroom guards pass. The highest actual reference magnitude is 0.14813301; the highest unclamped forward prediction is 0.15116076. Every original frame is valid under the diagnostic headroom definition. Neither reference nor prediction contains a ≥0.989999 or ≥0.99 channel sample, and unexpected prediction-ceiling counts are zero. No clipping or mask omission explains the observed full residuals.

All 108 fixed full/window/quantity records remain: 13 strict, 95 nonstrict, and four zero-reference-energy prefix MID records retain their undefined/floored-RR flags. They are overlapping metrics of four paired programs, not 95 independent scientific failures. All complete raw waveforms remain in the full scores. No transformed reference is counted as original FOCUS waveform acceptance or a sonic correction.

The independent audit recomputes all 108 scalar reductions with `math.fsum`, independently projects MID/SIDE and reimplements the guards/decision. All strict/strong decisions, clipping counts and zero flags agree. Maximum numerical reduction difference is 3.562e−13. A separate closed-form check of the constant-control states differs from the prescribed recurrence by at most 1.066e−13. The audit reuses the frozen forward predictor and does not claim a separate DSP implementation. No new model, reference call or core render was needed for this audit.

The useful constraint is that the current fixed-law scalar/Mix relation does not closely predict these active partial-Mix references, despite close neutral-prefix scores and complete headroom. The registered protocol does **not** permit a clean two-rate causal rejection because of the failed 96 kHz prefix guard. These observations do not distinguish active-dependent final makeup from changed dry/wet routing, detector/profile changes, or another waveform-transforming interaction. A null would also have left commuting upstream arrangements observationally indistinguishable. The earlier full-wet equal-target cancellation result remains intact on its narrower grid.

No extra capture, replacement input, alternate model or retrospective gate follows this outcome. Future work may prospectively address the neutral-prefix accuracy bound or active-dependent gain/routing with a new fixed discriminator; it must retain this inconclusive original result. No candidate patch, development qualification, source promotion, listening/ABX, native/ARM/MPC validation or audible identity is claimed.

The root acquisition is in `../oracle07-autogain-routing/`. `REFERENCE-RESULT.json` is the untouched frozen scorer output, `REFERENCE-RESULT-MANIFEST.json` links exact raw capture hashes and readback controls, and `REFERENCE-INDEPENDENT-AUDIT.json` records the scalar audit. Raw references remain root-owned and private. Analysis reads them pairwise and retains no duplicate NPY corpus or generated audio in this lane.
