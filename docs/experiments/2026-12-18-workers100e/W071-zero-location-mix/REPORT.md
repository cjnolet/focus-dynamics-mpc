# W071: linear physical zero-location Mix

**REJECT_LINEAR_PHYSICAL_ZERO_LOCATION_MIX**. The single fixed candidate retains original physical poles and linearly moves numerator zero locations with independent Mix and Bypass. All full-Mix Bypass identity checks pass; scientific panel gates determine the separate model verdict.

Internal Mix `m` resets to 1 and tracks clamped Mix with the original event-sample 20 ms recurrence even during Bypass. Outer `q` resets to 1 (first requested Bypass sets it to 0), tracks Bypass?0:1 with 10 ms entering and 20 ms leaving. Original master gain is `g`; internal master is `(1-m)+m*g`, and `w=m*g/master`. Original float adjacent-band division and SixthRoot produce rawRatio; original pole `p=z*rawRatio` stays fixed and numerator zero is binary64 `zeff=p+w*(z-p)` with the original Q. Numerator high-frequency gain is one. Top attenuation is `(1-w)+w*rawBand.back()`. Raw bands are unchanged. Output is `clip(input+q*(master*filteredWet-input))`. At exact `m==1`, raw float bands and the exact original `input+q*(g*originalWet-input)` arithmetic are preserved. No detector/curve/envelope law, fit, FIFO, staged delay or fallback changes.

PLAN-FREEZE.json pinned the one source, equations, source/library/data hashes and engineering/science scripts before outputs. The exact W064 fixed default19+fast+34 partial-Mix/Auto target selection gives 51 streams. Target requires at least 1% lower primary ABS and RR means and nonincreasing peak. Original strict/material/clipping/panel/nested gates remain unchanged.

| Whole-stream mean | E056 | W071 |
| --- | ---: | ---: |
| Target ABS | 0.0275604228516 | 0.0340981854299 |
| Target RR | 0.0857542005389 | 0.109784356574 |
| Target peak | 0.512783602947 | 0.532387292992 |
| Panel ABS | 0.0203749006047 | 0.0248826262708 |
| Panel RR | 0.0914343297974 | 0.110149374988 |
| Panel peak | 0.366758645201 | 0.38018976283 |

Primary target pass: False. Panel regression gates pass: False. Coverage: 51 full streams, 2072 original named records, 2 supplemental aliases; 2125 overlapping records total. Of 288 baseline strict records, 56 are lost. Material regressions: 589; unexpected clipping increases: 9 unique cases (18 convention entries). Invalid renders: 0. All 44 zero-reference records and 946 positive-delta records remain. Exact failure lists are in science/RESULT.json and original per-case JSON; means do not waive failures.

Engineering passes 144 cascade-control rows plus 360 direct zero-law rows/1080 direct frequency checks, 432 independent complex constant-frequency checks, 24576 paired sample updates proving internal Mix/raw detectors/bands/shelf coefficients and histories independent from Bypass, finite/domain/reset/block/zero-count/neutral-wire checks, and six input-relative onset/API0 cases. Actual cached full-Mix identity: 14 streams/5793774 channel samples, including live-bypass-steps-r48000. Twelve procedural full-Mix automation streams (initial active and initial Bypass across six rates) add 196608 bit-exact samples. Canonical q2 is actual Mix63 and is not an identity case; its RR is 0.220600723414→0.339570576506, with 0 unexpected clips.

The separately frozen Auto/Manual diagnostic uses eight partial-Mix63 probes (four Auto and four Manual) and eight Mix100 identity controls, all original full/nine named stereo windows and the already-proven identical permanent paired input. It cannot waive broad panel failures.

| Auto/Manual Mix63 | E056 RR | W071 RR |
| --- | ---: | ---: |
| w038-hard-auto-r048000 | 0.114228289 | 0.418801772 |
| w038-soft-auto-r048000 | 0.104946434 | 0.414118539 |
| w038-hard-auto-r096000 | 0.115717725 | 0.420118341 |
| w038-soft-auto-r096000 | 0.105467093 | 0.415362621 |
| w038-hard-manual-r048000 | 0.0540240802 | 0.237449441 |
| w038-soft-manual-r048000 | 0.0450655726 | 0.227000643 |
| w038-hard-manual-r096000 | 0.0545100341 | 0.238144402 |
| w038-soft-manual-r096000 | 0.0452339679 | 0.227765013 |

All eight Mix100 controls are bit-exact. Diagnostic flags: 0 strict losses, 72 material records, 0 clipping entries; 160 overlapping stereo records retained.

Only this assigned lane was written. No Waves load/new reference, source/index/Git/device action, candidate audio file or output corpus was created. No retune followed output inspection. Full248 runs only after target plus all fixed-panel gates qualify; skipped validations are enumerated in RESULT.json. Root owns any current-main Quick Match bank, native387/ARM/state/UI reconciliation and acceptance. There is no hardware CPU, listening, audible identity or vendor architecture claim.

The independent full-numerator versus residual transfer checks use the prospectively frozen budget `128*DBL_EPSILON*(1+|H|)*conditioning`, with normalized numerator/denominator magnitude conditioning accumulated over sections. The factor reserves arithmetic error for coefficient construction, complex sums/division and cascade products; it is a numerical implementation budget, not a global stability proof. Extreme direct-section ratios from 1e-4 to 1e4 are included; maximum observed complex error is 8.51e-10 and all conditioned checks pass. Stored-float first-sample comparisons use `8*FLT_EPSILON*(1+|y|)`; their observed error is zero. Independently optimized bounded Mix recurrences use `8*DBL_EPSILON*(n+1)` for per-update rounding and nonexpansive propagation; maximum difference is 5.55e-17. Paired same-arithmetic independence and full-Mix outputs remain exact. These bounds were frozen before outputs and no engineering correction or candidate retune was required.
