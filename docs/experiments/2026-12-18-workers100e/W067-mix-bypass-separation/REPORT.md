# W067: separate internal Mix and outer Bypass

**REJECT_SEPARATE_MIX_BYPASS_AMPLITUDE_TOPOLOGY**. The single fixed candidate separates W064 amplitude-band Mix from the outer Bypass crossfade. All full-Mix Bypass identity checks pass; scientific panel gates determine the separate model verdict.

Internal Mix `m` resets to 1 and tracks clamped Mix with the original event-sample 20 ms recurrence even during Bypass. Outer `q` resets to 1 (first requested Bypass sets it to 0), tracks Bypass?0:1 with 10 ms entering and 20 ms leaving. Original master gain is `g`; internal master is `(1-m)+m*g`, and each effective float band is `((1-m)+m*g*rawBand)/master`. The original float adjacent ratios, approximate sixth root and E056 shelves synthesize these bands. Output is `clip(input+q*(master*filteredWet-input))`. At exact `m==1`, raw float bands and the exact original `input+q*(g*originalWet-input)` arithmetic are preserved. No detector/curve/envelope law, fit, FIFO, staged delay or fallback changes.

PLAN-FREEZE.json pinned the one source, equations, source/library/data hashes and engineering/science scripts before outputs. The exact W064 fixed default19+fast+34 partial-Mix/Auto target selection gives 51 streams. Target requires at least 1% lower primary ABS and RR means and nonincreasing peak. Original strict/material/clipping/panel/nested gates remain unchanged.

| Whole-stream mean | E056 | W067 |
| --- | ---: | ---: |
| Target ABS | 0.0275604228516 | 0.0286878481651 |
| Target RR | 0.0857542005389 | 0.0853182579582 |
| Target peak | 0.512783602947 | 0.52339183831 |
| Panel ABS | 0.0203749006047 | 0.0210896264255 |
| Panel RR | 0.0914343297974 | 0.09048407696 |
| Panel peak | 0.366758645201 | 0.373705640044 |

Primary target pass: False. Panel regression gates pass: False. Coverage: 51 full streams, 2072 original named records, 2 supplemental aliases; 2125 overlapping records total. Of 288 baseline strict records, 56 are lost. Material regressions: 189; unexpected clipping increases: 12 unique cases (24 convention entries). Invalid renders: 0. All 44 zero-reference records and 419 positive-delta records remain. Exact failure lists are in science/RESULT.json and original per-case JSON; means do not waive failures.

Engineering passes 144 amplitude-control rows, 432 independent complex constant-frequency checks, 24576 paired sample updates proving internal Mix/raw detectors/bands/shelf coefficients and histories independent from Bypass, finite/domain/reset/block/zero-count/neutral-wire checks, and six input-relative onset/API0 cases. Actual cached full-Mix identity: 14 streams/5793774 channel samples, including live-bypass-steps-r48000. Twelve procedural full-Mix automation streams (initial active and initial Bypass across six rates) add 196608 bit-exact samples. Canonical q2 is actual Mix63 and is not an identity case; its RR is 0.220600723414→0.197740100972, with 0 unexpected clips.

The separately frozen W060 diagnostic uses four partial-Mix63 probes and four Mix100 identity controls, all original full/nine named stereo windows and the already-proven identical permanent paired input. It cannot waive broad panel failures.

| W060 Mix63 | E056 RR | W067 RR |
| --- | ---: | ---: |
| w038-hard-auto-r048000 | 0.114228289 | 0.044190862 |
| w038-soft-auto-r048000 | 0.104946434 | 0.0331120518 |
| w038-hard-auto-r096000 | 0.115717725 | 0.0470225939 |
| w038-soft-auto-r096000 | 0.105467093 | 0.0341813708 |

All four Mix100 controls are bit-exact. Diagnostic flags: 0 strict losses, 0 material records, 0 clipping entries; 80 overlapping stereo records retained.

The original engineering stopped before scientific scoring on796 exact independent Mix recurrence comparisons (maximum5.55e-17). Additive ENGINEERING-CORRECTION-FREEZE.json replaces only that inappropriate independent binary64 bit-equality predicate with8*epsilon*(sampleIndex+1), derived by bounding each independent bounded-state update and nonexpansive error propagation. Direct active-versus-Bypass Mix/raw detector/band/shelf/history identity and independent Bypass recurrence equality remain exact. The original failure is retained; candidate/source/equations and all scientific gates are unchanged.

Only this assigned lane was written. No Waves load/new reference, source/index/Git/device action, candidate audio file or output corpus was created. No retune followed output inspection. Full248 runs only after target plus all fixed-panel gates qualify; skipped validations are enumerated in RESULT.json. Root owns any current-main Quick Match bank, native387/ARM/state/UI reconciliation and acceptance. There is no hardware CPU, listening, audible identity or vendor architecture claim.
