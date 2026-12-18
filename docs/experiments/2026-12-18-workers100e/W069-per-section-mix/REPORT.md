# W069: original-pole per-SOS parallel Mix

**REJECT_ORIGINAL_POLE_PER_SOS_MIX**. One fixed candidate; no retune or fallback after results. This is cached development evidence, not vendor architecture identification or production acceptance.

Internal Mix m tracks clamped Mix with the event-sample 20ms one-pole independently of Bypass. Outer q enters Bypass in10ms and leaves in20ms, including the original first-call Bypass rule. With original master gain g, master=(1-m)+m*g and w=m*g/master. Every one of45 original-pole SOS sections processes its current stage input through the unchanged raw filter, then forms input+w*(filtered-input); w==1 uses the direct filtered result. The cascade top is (1-w)+w*rawBand.back and partial output is clip(input+q*(master*top*cascade-input)). At exact m==1 the original raw cascade/top/output arithmetic is retained. At exact m0 all filters still advance causally while the stage outputs are wire. No band-gain morph, model fit, FIFO, staging, alignment or detector change.

The source, executable/library, scripts, data and equations were frozen before outputs. The inherited fixed default19+fast+34 partial-Mix Auto target selection is51 streams. Target requires at least1% lower whole-stream ABS and RR means and nonincreasing peak, with every original strict/material/clipping/panel/nested gate retained.

| Whole-stream mean | E056 | W069 |
| --- | ---: | ---: |
| Target ABS | 0.0275604228516 | 0.0343351127962 |
| Target RR | 0.0857542005389 | 0.10866911145 |
| Target peak | 0.512783602947 | 0.550273733698 |
| Panel ABS | 0.0203749006047 | 0.0250271293266 |
| Panel RR | 0.0914343297974 | 0.10916212981 |
| Panel peak | 0.366758645201 | 0.392034070122 |

Target pass: False; panel regression pass: False. Retained 51 full streams, 2072 original named records and 2 supplemental aliases (2125 overlapping records). Of 288 baseline strict records, 56 are lost; 581 material regressions; clipping increases in 12 unique cases (24 convention entries); 0 invalid renders. All 44 zero-reference records and 910 positive-delta records remain. Exact failures are retained in science/RESULT.json. Means do not waive individual failures.

Minimal engineering passes 216 static rows and 648 independent complex-transfer checks at8/44.1/48/88.2/96/192kHz. The independent full numerator uses ((1-w)A+wB)/A and the implementation residual form uses1+wR/A; a prospective128*epsilon per-stage coefficient/complex-arithmetic bound includes denominator conditioning and is propagated through the45-stage product. Maximum response difference 1.93493e-11, maximum budget fraction 0.000587602. The independent event-sample prediction allows float32 storage rounding; maximum error 7.44794e-09. These are fixed-transfer implementation checks, not a proof of arbitrary time-varying stability or vendor internals.

Also pass: 18 block partitions, 6 reset replays, 6 zero calls, finite/control-domain tests, 768 exact-zero-Mix wire/causal-state samples, and 24576 paired Mix/Bypass updates with exact internal detector/band/pole/state independence. Independent Mix recurrence tolerance is8*epsilon*(n+1), bounding independently optimized bounded-state nonexpansive updates. Six input-relative onset/API0 checks pass. Cached actualMix100 identity: 14 streams/5793774 channel samples, including Bypass; twelve procedural streams add 196608 exact samples. Canonical q2 is actualMix63, not an identity case; RR 0.220600723414→0.327999259372, unexpected clips 0.

The diagnostic retains16 cached Auto/Manual streams, both knees at48/96kHz and Mix63/100, with original full+nine named stereo windows. These cannot waive panel failures.

| Mix63 probe | E056 RR | W069 RR |
| --- | ---: | ---: |
| w038-hard-auto-r048000 | 0.114228289 | 0.413273774 |
| w038-soft-auto-r048000 | 0.104946434 | 0.411389601 |
| w038-hard-auto-r096000 | 0.115717725 | 0.414278675 |
| w038-soft-auto-r096000 | 0.105467093 | 0.412467735 |
| w038-hard-manual-r048000 | 0.0540240802 | 0.233692502 |
| w038-soft-manual-r048000 | 0.0450655726 | 0.22563427 |
| w038-hard-manual-r096000 | 0.0545100341 | 0.23413199 |
| w038-soft-manual-r096000 | 0.0452339679 | 0.226256542 |

All eight Mix100 controls are bit-exact. Diagnostic flags: 0 strict losses, 72 material records, 0 clipping entries; 160 overlapping stereo records retained.

Only W069 was written. No new reference/plugin loads, production/shared checkout/index/Git/device action, saved candidate audio or full output corpus. Full248 is conditional on primary target and all panel gates; no extended ARM/native work after rejection. Current-main Quick Match bank compatibility needs later root work. Fresh references, actual387/native/ARM/state/UI, hardware CPU and listening remain untested. API/first-signal latency0 is separate from causal envelope/filter phase and hardware roundtrip latency.
