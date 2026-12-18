# W070: linear physical pole-ratio Mix

**REJECT_LINEAR_PHYSICAL_POLE_RATIO_MIX**. The single fixed candidate linearly interpolates physical shelf pole ratios with independent Mix and Bypass. All full-Mix Bypass identity checks pass; scientific panel gates determine the separate model verdict.

Internal Mix `m` resets to 1 and tracks clamped Mix with the original event-sample 20 ms recurrence even during Bypass. Outer `q` resets to 1 (first requested Bypass sets it to 0), tracks Bypass?0:1 with 10 ms entering and 20 ms leaving. Original master gain is `g`; internal master is `(1-m)+m*g`, and `w=m*g/master`. Original float adjacent-band division and SixthRoot produce rawRatio; the effective ratio is binary64 `1+w*(rawRatio-1)`. E056 shelves use that ratio and top attenuation `(1-w)+w*rawBand.back()`. Raw bands are unchanged. Output is `clip(input+q*(master*filteredWet-input))`. At exact `m==1`, raw float bands and the exact original `input+q*(g*originalWet-input)` arithmetic are preserved. No detector/curve/envelope law, fit, FIFO, staged delay or fallback changes.

PLAN-FREEZE.json pinned the one source, equations, source/library/data hashes and engineering/science scripts before outputs. The exact W064 fixed default19+fast+34 partial-Mix/Auto target selection gives 51 streams. Target requires at least 1% lower primary ABS and RR means and nonincreasing peak. Original strict/material/clipping/panel/nested gates remain unchanged.

| Whole-stream mean | E056 | W070 |
| --- | ---: | ---: |
| Target ABS | 0.0275604228516 | 0.0391893054367 |
| Target RR | 0.0857542005389 | 0.123805454565 |
| Target peak | 0.512783602947 | 0.537033364081 |
| Panel ABS | 0.0203749006047 | 0.0283349244117 |
| Panel RR | 0.0914343297974 | 0.120554035913 |
| Panel peak | 0.366758645201 | 0.383442048285 |

Primary target pass: False. Panel regression gates pass: False. Coverage: 51 full streams, 2072 original named records, 2 supplemental aliases; 2125 overlapping records total. Of 288 baseline strict records, 56 are lost. Material regressions: 639; unexpected clipping increases: 7 unique cases (14 convention entries). Invalid renders: 0. All 44 zero-reference records and 939 positive-delta records remain. Exact failure lists are in science/RESULT.json and original per-case JSON; means do not waive failures.

Engineering passes 144 pole-ratio-control rows, 432 independent complex constant-frequency checks, 24576 paired sample updates proving internal Mix/raw detectors/bands/shelf coefficients and histories independent from Bypass, finite/domain/reset/block/zero-count/neutral-wire checks, and six input-relative onset/API0 cases. Actual cached full-Mix identity: 14 streams/5793774 channel samples, including live-bypass-steps-r48000. Twelve procedural full-Mix automation streams (initial active and initial Bypass across six rates) add 196608 bit-exact samples. Canonical q2 is actual Mix63 and is not an identity case; its RR is 0.220600723414→0.391717300086, with 0 unexpected clips.

The separately frozen Auto/Manual diagnostic uses eight partial-Mix63 probes (four Auto and four Manual) and eight Mix100 identity controls, all original full/nine named stereo windows and the already-proven identical permanent paired input. It cannot waive broad panel failures.

| Auto/Manual Mix63 | E056 RR | W070 RR |
| --- | ---: | ---: |
| w038-hard-auto-r048000 | 0.114228289 | 0.4995504 |
| w038-soft-auto-r048000 | 0.104946434 | 0.464784007 |
| w038-hard-auto-r096000 | 0.115717725 | 0.501034236 |
| w038-soft-auto-r096000 | 0.105467093 | 0.466112121 |
| w038-hard-manual-r048000 | 0.0540240802 | 0.313160823 |
| w038-soft-manual-r048000 | 0.0450655726 | 0.272250372 |
| w038-hard-manual-r096000 | 0.0545100341 | 0.314091569 |
| w038-soft-manual-r096000 | 0.0452339679 | 0.273150907 |

All eight Mix100 controls are bit-exact. Diagnostic flags: 0 strict losses, 72 material records, 0 clipping entries; 160 overlapping stereo records retained.

Only this assigned lane was written. No Waves load/new reference, source/index/Git/device action, candidate audio file or output corpus was created. No retune followed output inspection. Full248 runs only after target plus all fixed-panel gates qualify; skipped validations are enumerated in RESULT.json. Root owns any current-main Quick Match bank, native387/ARM/state/UI reconciliation and acceptance. There is no hardware CPU, listening, audible identity or vendor architecture claim.

The scoped novelty scan and reviewed prior equations are in NOVELTY.json: amplitude/geometric-band morphs, scalar placement and complete-cascade or stage-audio mixtures differ from this fixed physical-pole equation. The independent static transfer check uses full biquad numerators against residual coefficients and retains the existing approximate SixthRoot. Its a priori bound is `128*DBL_EPSILON*(1+|H|)*conditioning`, with conditioning accumulated from each section numerator/denominator magnitude; first stored-float checks use `8*FLT_EPSILON*(1+|y|)`. Independent bounded Mix recurrences use `8*DBL_EPSILON*(sampleIndex+1)`; directly paired identical-arithmetic state comparisons remain exact. No tolerance was selected from outcomes.
