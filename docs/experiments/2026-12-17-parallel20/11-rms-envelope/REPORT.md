# RMS-envelope experiment 11

**Both fixed arms rejected at the first necessary Soft96 Manual witness.** Each arm covers one original 288,000-frame stream plus all105 named windows,106 records. The other three Manual streams, q2, startup prefixes, warm Threshold/Speed anchors, near-unity case and remaining224 suite were not rendered after this decisive failure. The required four-Manual mean-ABS decrease of at least1e-6 remains **unevaluated**.

Both arms replace the absolute-amplitude envelope with `V += (inst²−V)*c_arm`, selecting attack/release using `inst²>V`, then expose amplitude `sqrt(max(V,0))`. Here `inst=abs(existing filtered MID)*existing detectorScale`; V resets to0. `original_tau` uses the existing interpolated coefficient, while `2tau` uses `1−sqrt(1−c)`. No coefficient fitting, initialization sweep, fallback or other processing change was permitted.

| Arm | Full ABS RMS | Full relative RMS | Full peak error | Material records |
| --- | --- | --- | --- | --- |
| original_tau | 0.049095543988 → 0.0020294657054 | 3.5930313119 → 0.14852536979 | 1.0027817227 → 0.076571956277 | 67 |
| 2tau | 0.049095543988 → 0.0026155439877 | 3.5930313119 → 0.19141719761 | 1.0027817227 → 0.064820758998 | 70 |

Unexpected clipping falls from1,356 channel samples to0 in both arms (the legacy.99 count also falls to0). Each has0 strict losses and0 increased clipping-count cases. Those improvements do not override the67/70 original material regressions: all are RR regressions, with32/42 also failing the peak gate. These include stereo, MID and normalized-SIDE records. For example, the original first-three-sample stereo step window RR rises from0.00990921 to0.23289805 /0.18114795. All failed records and every positive delta remain in `RUN.json`; compact outcomes are in `SCALAR-RESULTS.json`.

All4,483 current-main baseline scalars reproduced exactly before candidate processing, using the normative current-main mapping rather than historical inventory prediction paths. Additive rescoring of the two saved arrays reproduces all212 candidate records and every strict/material/clipping decision exactly. Each arm passes20 analytic attack/release step vectors (327,680 band/sample checks), exact interpolated-coefficient checks, zero reset,12 block comparisons with reset rerenders, and21 zero-onset/API-latency checks. Maximum closed-form power errors are1.91e-17 /2.26e-17. Causal detector response was never treated as audio latency.

Both private archives come from exact main `14090be2b0d0f14ff5ecdd95071d424c13d2b05a`; only the assigned detector recurrence/state in `include/focus/dynamics.hpp` differs. The387-parameter MPC wrapper, IDs/order, UID FQsg, FreqHeads, four programs, statev2/8,944 bytes, version and other DSP paths are unchanged. Minimal patches and source/library hashes are retained per arm. `FINAL-PINS.json` seals the evidence.

Prior Amp4 four-law identification was confounded and is not asserted as vendor architecture or current-main acceptance. The rejected prior two-stage absolute-envelope hypothesis remains distinct. All224 cases are already-seen development evidence; this is partial candidate coverage, with no fresh or audible-identity claim. No production checkout, reference plugin, hardware, install, push or merge changed. A pre-freeze anchor-metadata assertion was corrected to retain all three original quantities before any candidate DSP processing; the record is in `PREFLIGHT-CORRECTION.json`.
