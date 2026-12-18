# W075: power-domain attenuation Mix

**REJECT_POWER_ATTENUATION_MIX**. One fixed power-mean candidate, no retune or fallback. Target pass: False; all fixed-panel regression gates pass: False.

Internal Mix m uses the event-sample 20 ms recurrence independently from outer Bypass q (10 ms entering, 20 ms leaving), both reset at unity; initial Bypass sets q to zero. With original gain g, master=1−m+m·g and w=m·g/master. Effective bands are float(sqrt((1−w)+w·rawBand²)); the original float adjacent ratios, approximate sixth root, accepted E056 shelves and effective top-band attenuation remain. The internal output is master·wet and the final output clips input+q·(internal−input) to ±.99. Exact m1 preserves original raw floats and original output arithmetic; m0 has unity effective bands/master. This power interpolation differs from amplitude, geometric, harmonic and prior RMS-detector studies. Raw gain/detector/reduction getters are unchanged.

The equation, source/library/data hashes, case order, edge cases, error budgets and gates were frozen before outputs. The fixed panel is the same W064v2/W067 51 streams with 34 partial-Mix/Auto targets requiring at least 1% lower ABS and RR means plus nonincreasing peak. Original strict, material, per-case clip and panel/nested mean gates remain mandatory.

| Whole-stream mean | E056 | W075 |
| --- | ---: | ---: |
| Target ABS | 0.0275604228516 | 0.0398699302391 |
| Target RR | 0.0857542005389 | 0.118234231332 |
| Target peak | 0.512783602947 | 0.579307901355 |
| Panel ABS | 0.0203749006047 | 0.0286137051603 |
| Panel RR | 0.0914343297974 | 0.11366647292 |
| Panel peak | 0.366758645201 | 0.410625447435 |

Coverage: 51 full streams, 2072 original named records and 2 supplemental aliases (2125 overlapping records). Of 288 baseline strict records, 56 are lost; 628 material records; clipping increases in 12 cases (24 convention entries); 0 invalid cases. All 44 zero-reference flags and 754 positive-delta records remain. Means never waive failures; exact lists remain in science/RESULT.json.

Minimal engineering passes 224 independent hypot power-identity/domain rows, 144 control rows, 432 full-numerator-vs-residual complex response checks, 24576 paired Bypass-independent internal-state updates, reset/block/zero-count/neutral-wire/finite checks and 6 input-relative onset/API0 cases. Max scalar power-oracle error 1.11e-16; max complex response error 2.34e-16. Prospectively derived coefficient/denominator-conditioned roundoff budgets are retained; same-arithmetic identities stay exact. These checks validate the defined model, not vendor internals or arbitrary time-varying stability.

Full-wet identity passes on 14 cached streams/5793774 channel samples, including Bypass, and 12 procedural streams/196608 samples. Canonical q2 is actual Mix63, excluded from identity: RR 0.220600723414→0.239024871799, unexpected clips 0.

The frozen casewise diagnostics retain all eight existing Manual/Auto × Hard/Soft × 48/96 kHz Mix63 probes plus their eight paired Mix100 controls, with each complete stream and all nine named stereo windows. No new reference calls, fitting, alignment or masking.

| Partial Mix63 | E056 RR | W075 RR |
| --- | ---: | ---: |
| w038-hard-auto-r048000 | 0.114228289 | 0.180167883 |
| w038-soft-auto-r048000 | 0.104946434 | 0.203128273 |
| w038-hard-auto-r096000 | 0.115717725 | 0.18085282 |
| w038-soft-auto-r096000 | 0.105467093 | 0.203351714 |
| w038-hard-manual-r048000 | 0.0540240802 | 0.0721938831 |
| w038-soft-manual-r048000 | 0.0450655726 | 0.0779858897 |
| w038-hard-manual-r096000 | 0.0545100341 | 0.072438822 |
| w038-soft-manual-r096000 | 0.0452339679 | 0.0780583892 |

All eight Mix100 controls are bit-exact; diagnostics contain 160 overlapping records, 0 strict losses, 54 material records and 0 clipping entries. Diagnostics cannot waive broad panel failures. Standard-library scalar gate audit agrees; fsum mean discrepancy is 1.39e-17.

Only this lane was written. No Waves load, Git/production/source/index/device change, retained candidate audio, output corpus, FIFO, gain fit, resampling or alignment occurred. Conditional full248 is run only after target and all panel gates qualify. No extended ARM/native validation follows rejection. Current-main Quick Match bank and 387-wrapper integration remain separate, with no promotion, hardware CPU, listening or audible-identity claim.
