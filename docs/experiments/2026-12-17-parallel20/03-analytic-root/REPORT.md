# Analytic double sixth root — rejected

One fixed candidate replaced only the approximate root-LUT call with `std::pow(double(bandGain[r])/double(bandGain[edge]), 1.0/6.0)` on exact current main `14090be`. The existing band gains remain float. Three second-order sections per shelf require a sixth root: their DC gain is the pole ratio to power −6. The identity predicate, wire branch, physical x/y history updates, DF1 realization, crossover geometry, bounded Knee, controls, smoothing, version and MPC wrapper remain unchanged. The existing unused LUT member/preparation was retained.

This is a current-baseline adaptation of earlier root-precision research, not a new acceptance claim. The prior old0.5.0 candidate used a LUT plus a local Taylor nonunity guard and failed a cold-stream test in its69-case replay. Prior exact-root scalar realization tests were not whole-bank validation. This candidate uses analytic roots everywhere and double division of individually cast float gains; its source differs and no older candidate outputs were reused.

The source, library, data, helper, witness order, targets and gates were frozen before any candidate output in `PLAN-FREEZE.json` (`14754c2685ea0731ce171f42acc3e164ee34e39a570f99392483dfffabe6aff5`). Canonical b95 baseline metrics for all10 planned witnesses/569 records were recomputed exactly before candidate scoring, using the current-main prediction mapping rather than historical inventory predictions. Every input/reference/current-baseline and frozen source/helper pin was rechecked unchanged.

| Witness | Baseline RR | Candidate RR | Unexpected clips |
| --- | ---: | ---: | ---: |
| q2, full |12.143335493 |0.220600738 |101302 →0 |
| case08, full |0.157130108 |0.157152267 |1273 →1274 |
| case08, original first480 |0.036800200 |0.043631753 |Scored within full stream |

q2 meets the frozen90% RMS-reduction and zero-unexpected-clip targets (98.183360% RMS reduction). It remains far from strict waveform agreement. Case08 is decisive: RR increases by0.006831552789 and peak error by0.029396422207 on `[0,480)`, failing both material limits. The two original aliases (`first-signal-post5ms` and `frame0-first5ms`) are retained as two failed records for the same physical window. Its full unexpected-clipping count also rises from1273 to1274 under both the normative.989999 and legacy.99 definitions. These are count increases, not merely new locations.

Coverage stops at2 full streams +27 named windows =29 records. There are0 baseline strict records and0 candidate strict records in this partial scope, with0 strict losses. Guard44 first882, all4 active/manual Auto Gain streams, both warm Threshold/Speed anchors and near-unity unseen06 remain unrun. Full193/195/199/224 means were not evaluated. CPU was not measured after this necessary sonic veto. No gates were waived and no second variant was tried.

Engineering checks pass:81 root checks (maximum relative power-reconstruction error5.55112e−16),34020 fixed-transfer checks (maximum absolute error8.32848e−9, below the prospective1e−8 bound),128 exact unity/history samples, reported latency and neutral impulse onset0 at44.1/48/96/192kHz, and16 block-size comparisons across1/37/128/511 frames. Each sonic stream starts with a fresh core; an explicit reset-after-audio test was not separately performed before rejection. Static numerical correctness does not establish a suitable modulated state policy.

Artifacts: `SUMMARY.json` contains portable scalar outcomes/all failed gates; `SCALAR-RESULTS.json` preserves every scored window and private provenance; `source.patch` is the one-line source change; `SOURCE-LIBRARY-MANIFEST.json` and `FINAL-OUTPUT-PINS.json` pin source/library/outputs. Candidate waveforms and binaries remain private local evidence. No reference plugin was loaded, production checkout edited, hardware touched, or source promoted. No audible identity is claimed.
