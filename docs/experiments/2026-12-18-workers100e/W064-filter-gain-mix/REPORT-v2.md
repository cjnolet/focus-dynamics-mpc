# W064: amplitude-domain filter-gain Mix (corrected report)

**Rejected after the complete fixed 51-stream panel.** Applying Mix to per-band amplitude improves the separate W060 probes, but loses three strict Bypass matches, produces 118 material record regressions and increases unexpected clipping in 12 cases. No model retune or conditional full248 run followed.

The single frozen model uses the original event-sample 20 ms gain/Mix states and 10 ms Bypass state. For partial blend b and master g, `m=1-b+b*g` and `e[j]=float((1-b+b*g*rawGain[j])/m)`. The original float adjacent ratios, approximate sixth root and accepted E056 shelves synthesize e; the top-band attenuation is e[15] and the final output is `clamp(m*wet,-.99,.99)`. At actual `b==1`, the original float gains and original `input+b*(g*wet-input)` expression are preserved exactly. Raw detector/band-gain getters and reduction meters are unchanged. There is no added FIFO, delay, reset, coefficient fit or alternative.

Prior gain-placement studies repositioned wet scalars or shelf numerators while keeping parallel audio Mix. W022 combined two whole wet realizations. W053/W054 tested master routing. This model instead changes the amplitude profile entering synthesis. W060 motivates the test without proving this architecture; the scoped novelty scan found only that prospective W060 reference.

Before outputs, PLAN-FREEZE.json pinned the exact source/library/math, engineering executable, cached data and order. The panel is default19, the three fast rate analogues and all inventory-order nonbypassed partial-Mix/active-Auto cases, deduplicated to 51. The 34 selected Auto/partial-Mix cases form the target: at least 1% lower primary ABS and RR means with nonincreasing peak. Every existing strict/material/clipping/mean gate remains mandatory.

| Whole-stream means | E056 | Candidate |
| --- | ---: | ---: |
| Target ABS | 0.0275604228516 | 0.0281158453994 |
| Target RR | 0.0857542005389 | 0.0843527938359 |
| Target peak | 0.512783602947 | 0.51023297627 |
| Panel ABS | 0.0203749006047 | 0.0207152769575 |
| Panel RR | 0.0914343297974 | 0.0899505401045 |
| Panel peak | 0.366758645201 | 0.36493306535 |

Target ABS worsens 2.0153%; RR improves 1.6342%. The failure is scientific, not an invalid/nonfinite render. Coverage retains 51 primary and 2,072 original named records, plus two supplemental aliases: 2,125 overlapping records. All 288 baseline strict records are counted; three are lost, all in live-bypass-steps-r48000. The 118 material records include 0 supplemental aliases. Both clipping conventions flag the same 12 cases, producing 24 convention entries. For example Hard88k clips rise 3,622→5,049 and case08 rises 1,273→2,029. All 44 zero-reference records and 359 positive-delta records are retained. Lower RR/peak means do not waive the ABS, strict, material or clipping failures.

Minimal engineering passes 144 control rows and 432 independent complex constant-frequency checks at six rates (8/44.1/48/88.2/96/192 kHz); maximum response error is 1.25e-14 and first-sample stored-float error is zero. The checks verify the defined effective amplitude/coefficients and original root approximation, rather than exact ideal telescoping or vendor internals. Finite/control-domain checks, 18 block partitions, six resets, six zero-count calls and six input-relative onset/API0 cases pass. Thirteen genuinely full-wet fixed-panel streams are uint32-exact over 5,591,614 channel samples. Canonical q2 has actual Mix63 and is excluded from that identity set, as correctly recorded by the original identity JSON. Its original full-wave RR improves .220600723414→.197740100972, ABS .012125614985→.010869050175 and peak .128186777234→.123735859990, with zero unexpected clips; its raw sample hash changes. The initial prospective/progress/report prose mistakenly assumed q2 was full wet. Q2-REPORTING-CORRECTION.json preserves the correction and exact raw hashes; no forced-fullwet q2 variant was rendered. Six procedural full-wet control-automation streams add 49,152 exact channel samples. All 51 cached E056 baselines and scalar metadata were reproduced before candidate scoring.

The separately frozen W060 diagnostic uses all eight existing same-input reference streams, original raw128 calls and all nine named windows plus the primary record (80 overlapping stereo records). There is no alignment, gain fit or mask. Partial-Mix full-wave RR changes:

| W060 Mix63 | E056 RR | Candidate RR |
| --- | ---: | ---: |
| w038-hard-auto-r048000 | 0.114228289 | 0.044190862 |
| w038-soft-auto-r048000 | 0.104946434 | 0.0331120518 |
| w038-hard-auto-r096000 | 0.115717725 | 0.0470225939 |
| w038-soft-auto-r096000 | 0.105467093 | 0.0341813708 |

All four Mix100 diagnostic streams are bit-exact to E056. These eight diagnostic streams have zero new strict/material/clipping flags, but remain development mechanism evidence and cannot override the broad rejection. The original diagnostic runner stopped on a stale capture TemporaryDirectory path after the main panel had completed. Its traceback and frozen script remain unchanged. DIAGNOSTIC-PATH-CORRECTION-FREEZE.json authorizes only reuse of the paired permanent input, whose identical bytes/hash were already established by W060; all eight diagnostics then completed. No model, controls, windows, data bytes or gates changed.

Only this lane was written. No Waves load/new reference, source/index/Git/device change, saved generated audio or full output corpus was created. The candidate is an E056 research copy and must not replace current main’s Quick Match bank or 387-parameter wrapper. Full248, fresh reference, native387/ARM/state/UI, MPC CPU, listening and audible identity remain untested. API latency and first-signal onset are zero on the engineering cases; causal filter/envelope phase and hardware roundtrip latency are separate. Root owns any future model and acceptance.
