# Lane09 — top analysis cutoff at center

**Rejected.** The four-manual-stream improvement target passes, but the necessary strong-limiting guard increases unexpected clipping. No DSP change is eligible for promotion.

One fixed preparation expression changes band15's analysis high-pass cutoff from the lower geometric crossover **16016.64412284403Hz** to its actual stored center **19555.517578125Hz**. BW6 order/Q, prewarp, safe clamp/disable behavior and all other bands remain unchanged. Audio shelves, detector law, state, gain and controls are unchanged. This differs from the prior rejected extra-edge-filter experiment; no new filter was added and no fit, sweep or fallback was used.

Baseline: exact main `14090be2b0d0f14ff5ecdd95071d424c13d2b05a`. All224 cached baseline streams and4,259 named windows (4,483 records) recompute exactly against the authoritative current-main b95 prediction mapping before candidate audio. Historical inventory prediction fields were not used.

| Manual stream | Baseline full ABS | Candidate full ABS |
| --- | ---: | ---: |
| soft-manual-r096000 | 0.0490955439878 | 0.0490955047215 |
| hard-manual-r048000 | 0.000383572190841 | 0.000311702452181 |
| soft-manual-r048000 | 0.000372442319494 | 0.000303439165725 |
| hard-manual-r096000 | 7.95039173033e-05 | 7.54076779641e-05 |

The four-stream mean ABS decreases **0.012482765603871 → 0.012446513504343**, an absolute reduction **3.6252099528624e-05**, exceeding the fixed1e-6 target. Soft96 remains strongly mismatched and clipped; this mean improvement does not establish identity.

Witnesses were rendered in the frozen order: SoftManual96, HardManual48, SoftManual48, HardManual96, q2, then case08. Every rendered stream retains its full input and all original windows. Coverage is **6 full streams +447 named windows =453 records**. All tested strict passes are preserved, with0 strict losses and0 material RR/peak regressions. Baseline and candidate each pass 55 of these453 strict records.

The decisive case is `new-reset08-strong-limiting-mix-output-r96000`: unexpected ceiling counts increase **1273 →1282** at both the normative.989999 threshold and legacy.99 threshold, with reference magnitude below.9. There are25 newly clipped locations and16 removed locations; the net count increase is9. Full ABS increases.106638280740666→.106818739798823. On the original first480 frames, ABS improves.032079273724335→.032069466229585; RR improves.036800200075025→.036788949266415; peak worsens.273612357676029→.273779287934303 within its material allowance. These prefix diagnostics do not erase the full-stream clipping failure.

Execution stopped at that fixed necessary veto. ColdSoft44.1, warm Threshold/Speed anchors, near-unity and the remaining224-stream/group means were not rendered or claimed. q2 remained severely mismatched (ABS.667474741408295→.667473945038636). No complete-suite acceptance is claimed.

Engineering passes at10 rates from8–192kHz: all analysis impulse outputs finite; expected top-center filter and all other bands agree exactly; the6 enabled top-cutoff transfer magnitudes match sqrt(.5) within5.55e-16. The4 low-rate cases preserve the existing disabled-top safety behavior. All20 whole-DSP neutral/active impulse checks retain input/output onset frame64 (delta0) and report latency0. These synthetic checks are separate from dynamics attack timing.

Private artifacts: [scalar results](SCALAR-RESULTS.json), [summary](SUMMARY.json), [engineering](ENGINEERING.json), [frozen plan](PLAN-FREEZE.json), [source patch](source.patch), [source manifest](SOURCE-LIBRARY-MANIFEST.json). Captured references, dense outputs and libraries remain local and are excluded from public report material.

Candidate dynamics SHA256: `976ef7dc82f84c8fbc446613cf45d203dd27ed26e43e171d94b952aee8d615de`. Candidate CAPI SHA256: `f6af12a6898e46248f55c2f4f8cda5eb45dbac357fd20ddde2c9f42516dea479`. Plan SHA256: `9b4abc14ea6e5cd3c41b0bd98fbf51886eddcabf0a72a5b12d2010a4b47c3051`.

No reference/plugin loads, production edits, installs, hardware changes or publishing occurred. This is seen development evidence and does not establish audible identity or a vendor architecture.
