# W074: harmonic inverse-gain Mix

**REJECT_HARMONIC_INVERSE_GAIN_MIX**. One prospectively frozen model; no retune, calibration or fallback. Cached development test only, with no production acceptance or claim about vendor internals.

Internal Mix m follows its own event-sample 20ms recurrence. Outer Bypass q enters in10ms and leaves in20ms, preserving first-call Bypass initialization. With original master g, master=1-m+m*g and w=m*g/master. The effective float band is 1/((1-w)+w/rawBand). Original float adjacent ratios, approximate sixth root and accepted E056 shelves synthesize those bands; the effective top band multiplies the cascade. Output is clip(input+q*(master*wet-input)). Exact m1 uses the original raw bands and exact original root/top/output arithmetic; exact m0 yields unity. Raw detectors/gain laws/getters remain unchanged. No audio FIFO, gain fit, staging, alignment or timing change.

This weights inverse gain/compression depth and differs from arithmetic W064/W067, geometric W065, local audio mixtures W069/W072, pole-ratio W070 and zero-location W071. Scoped prior reports contained no same harmonic model; W060/W066 identify non-parallel Mix behavior without proving this architecture. Source/library/data/equations/order/targets/gates were pinned before outputs.

The unchanged51-stream panel includes34 partial-Mix/Auto targets. Target ABS and RR means must fall by at least1%, with nonincreasing peak; strict/material/clipping/panel/nested gates remain mandatory.

| Whole-stream mean | E056 | W074 |
| --- | ---: | ---: |
| Target ABS | 0.0275604228516 | 0.0470243486979 |
| Target RR | 0.0857542005389 | 0.147568896999 |
| Target peak | 0.512783602947 | 0.565156274787 |
| Panel ABS | 0.0203749006047 | 0.0337353467664 |
| Panel RR | 0.0914343297974 | 0.139567187066 |
| Panel peak | 0.366758645201 | 0.402687602282 |

Primary target pass: False; regression pass: False. Actual coverage is 51 whole streams, 2072 original named records and 2 supplemental aliases: 2125 overlapping records. Of 288 baseline strict records, 56 are lost; 682 material records; clipping increases in 6 unique cases/12 convention entries. Invalid renders: 0. All 44 zero-reference flags and 1004 positive-delta records remain. See science/RESULT.json for exact failure records; means waive no failures.

Minimal engineering passes 216 static profiles and 648 independent complex-response checks at8/44.1/48/88.2/96/192kHz. Full B/A numerators are compared to residual implementation coefficients with a prospective128eps local arithmetic/conditioning bound propagated through the45SOS product. Max response difference 7.70612713e-11, max budget fraction 0.000702379481. Independent harmonic algebra uses raw/((1-w)*raw+w), allowing float32 band rounding; 3672 domain/algebra rows pass. First-sample independent numerator error max 7.44794301e-09, under the predeclared float32 budget. No false exactness test is imposed on independently optimized binary64 expressions.

Finite/domain/neutral-wire, 18 block partitions, 6 resets, 6 zero calls and six input-relative onset/API0 cases pass. 768 exact-m0 wire samples pass. 24576 paired sample updates retain identical internal Mix/raw bands/detectors/shelf coefficients and histories across Bypass; independent recurrence uses8eps*(n+1). All51 baseline streams/scalars reproduce E056. Full-wet identity covers 14 cached streams/5793774 channel samples including Bypass, plus12procedural streams/196608 channel samples. Canonicalq2 is actualMix63, not fullwet; RR 0.220600723414→0.506327850854, unexpected clips 0.

The eight cached partial-Mix63 Auto/Manual probes plus eight pairedMix100 diagnostics preserve all original full/nine named stereo windows. They cannot override broad gates.

| Mix63 probe | E056 RR | W074 RR |
| --- | ---: | ---: |
| w038-hard-auto-r048000 | 0.114228289 | 0.727872112 |
| w038-soft-auto-r048000 | 0.104946434 | 0.743883936 |
| w038-hard-auto-r096000 | 0.115717725 | 0.728395115 |
| w038-soft-auto-r096000 | 0.105467093 | 0.743963546 |
| w038-hard-manual-r048000 | 0.0540240802 | 0.662924493 |
| w038-soft-manual-r048000 | 0.0450655726 | 0.674775692 |
| w038-hard-manual-r096000 | 0.0545100341 | 0.662998738 |
| w038-soft-manual-r096000 | 0.0452339679 | 0.674725765 |

All8Mix100 diagnostics bit-exact. Diagnostic flags: 0 strict losses/72 material/0 clipping entries; 160 overlapping records retained.

Only W074 was written. No Waves loads/new captures, Git/production/device changes, saved candidate audio, corpus materialization or subagents. Conditionalfull248 and ARM/native expansion are skipped after rejection. Current-main QuickMatch compatibility is root-owned and separate; actual387/ARM/state/UI, fresh reference, hardware CPU and listening are untested. Zero API/first-signal latency is separate from causal filter/envelope phase and host/hardware roundtrip.
