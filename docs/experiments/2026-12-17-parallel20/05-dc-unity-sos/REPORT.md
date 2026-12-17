# NEW20 lane05: DC-unity SOS — engineering rejection

The single fixed candidate fails the frozen static fullbank-equivalence requirement. It is rejected before sonic witness rendering. No source promotion is eligible.

For current SOS ratio `r`, the existing numerator/denominator have DC gain `r^-2`. Scaling each numerator by `r²` makes the ideal SOS DC-unity without moving poles or zeros. With three SOS per edge and fifteen edges, replacing the current final high-band gain `G15` with the assigned final low-band gain `G0` changes the fixed fullbank transfer by

`K = (G0/G15) × product(r_edge^6)`.

Exact sixth roots would telescope to `K=1`. The preserved production float division and interpolated float sixth root do not telescope within the required bound. No root replacement, global correction, fallback placement, gain fit, tuning, or second variant was introduced.

| Engineering check | Result |
| --- | ---: |
| Rates | 44.1 / 48 / 96 / 192 kHz |
| Fixed gain patterns per rate | 8 |
| Frequencies per rate/pattern | 513, DC through Nyquist |
| Fullbank transfer comparisons | 16,416 |
| Absolute complex-transfer bound | 1e-8 |
| Violations | 11,023 in 24 / 32 rate-pattern combinations |
| Maximum absolute transfer difference | 3.14657545375e-06 |
| Maximum analytic telescope `abs(K-1)` | 3.14654101952e-06 |
| Separate coefficient/evaluation roundoff `abs(C-K*B)` | 7.27262694511e-11 |

The first fixed-order failure is descending36dB at44.1kHz/DC: absolute difference5.40509288549e-7. The maximum occurs in `irregular36dB` at 192000Hz, frequency bin 0. Roundoff is reported separately and is well below1e-8; the mismatch is the preserved root/gain telescope defect, not an implementation-specific demand for exact floating-point unity.

This was an explicit adaptation to exact current main14090be, with its installed050 crossover endpoints and bounded Knee correction. The two old historical052 canonical pre/post failures remain rejected; this study used natural physical DF1 x/y histories, no unity bypass, and only final/post-bank G0 placement. Static equivalence would not establish correct dynamic state behavior, even if it passed.

Only `include/focus/live_shelf.hpp` and the final bank gain/comment in `include/focus/dynamics.hpp` differ inside the private archive. All other 276 archived files are unchanged, including MPC387 parameter/order/statev2-8944/four-program/FQsg/FreqHeads/version source. No production checkout, index, reference host, device, deployment or remote was changed.

The source/library/data/order/targets/gates freeze preceded every candidate test output. All1,000 frozen pins were verified before and after the test. The exact witness order was frozen as q2, case08/full+originalfirst480, guard44/full+originalfirst882, four Manual AutoGain streams, warm Threshold/Speed10/40, near-unity unseen06 Priority. They were not run after the necessary engineering veto. Sonic coverage is **0 full streams / 0 named windows / 0 records**; no224 replay, sonic means, sonic regression, latency/onset or audible-identity result is claimed. Baseline scalar rescoring was likewise unnecessary because candidate sonic scoring never started. All224 cached streams remain seen development data.

Evidence: [derivation](DERIVATION.md), [frozen plan](EXPERIMENT-FREEZE.json), [scalar result](SCALAR-RESULTS.json), static detail (`STATIC-DETAIL.json`; local artifact omitted), [exact source patch](source.patch), [source manifest](SOURCE-MANIFEST.json), build record (`BUILD.json`; local artifact omitted), final pins (`OUTPUT-PINS.json`; local artifact omitted).

Pins: freeze `ab9fd53227eab9aa1443675980ee7949ba80ce34f8d5f079dacaecf919dfbc61`; patch `f288f425145413a432c7463f52fc358578ddc08a412aaec72aec74e74ea3b8f9`; candidate CAPI `aef2bb2c867614d183d0b05c6c3eff67d52ac854c4bba966538dace7147b7592`. Binaries, private arrays and absolute-path manifests remain local and must not be published as report attachments. No new reference calls occurred.
