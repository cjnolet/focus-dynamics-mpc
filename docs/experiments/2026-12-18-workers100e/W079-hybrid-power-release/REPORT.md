# W079 — original attack with hybrid power release

**REJECT_PROSPECTIVE_TEST.** One fixed candidate completed the frozen default19 plus fast3 union (21 unique streams). Engineering passes; the fast3 target passes=False, panel regression gates pass=False. No candidate source is promoted.

Rising input retains the exact original amplitude attack expression. At zero forcing the exact original release arithmetic is retained, and equal input/state returns the state exactly. Only positive falling input uses `r2=2*r-r*r` from the original represented binary32 release promoted to double, then `sqrt(max(0,old²+r2*(I²-old²)))`. This preserves ideal zero-forcing decay while changing program-dependent forcing. There is no fitted constant, additional state, gain-law change, FIFO, delay, calibration, resampling or alignment. All coefficient tables, analysis, curves, gain laws and accepted E056 shelf policy are unchanged. Earlier RMS/log/W015/W045/W061 candidates have different equations; scoped review found no exact prior hybrid.

| Fast3 equal-case full mean | Current E056 | W079 |
| --- | ---: | ---: |
| Absolute RMS | 0.021572815884483 | 0.021549268327946 |
| Relative RMS | 0.31988525453648 | 0.31953608724252 |
| Peak error | 0.24209699531396 | 0.24037567029397 |

Fast3 ABS/RR change by 0.10915384% / 0.10915392% lower; the prospective requirement is at least1% lower and nonincreasing peak. These are three rate analogues of one program, not independent music cases. There are 0 strict losses, 326 material records, and 8 increased clipping convention entries. All 485 records with any positive ABS/RR/peak delta remain in SCALAR-AUDIT.json; no mean waives an individual failure. Original windows, both clipping conventions, samples and zero-reference flags are retained.

Coverage: 21 full streams, 827 original named records, 2 supplemental physical-prefix aliases. Full248 evaluated=False. Rejected candidates receive no further ARM/native/state/UI/CPU work. `science/RESULT.json` and case JSON retain every veto and exact scores.

The independent90-digit Decimal convex-power implementation checks 1225 scalar rows and 12288 recurrent samples. Its local numerical budget is derived as32 binary64 unit roundoffs times input/state scale, accumulated for the nonexpansive recurrence; changed arithmetic is not required to be bit-exact. Original rising/zero branches, static fixed points and zero tails are separately tested bit-exact. Minimal actual-process/domain/reset/block/onset engineering is in ENGINEERING-RESULT.json; API and input-relative signal onset remain0 in the tested cases. Causal detector/filter timing is distinct from API signal latency. This validates the defined model, not vendor architecture or sonic identity.

Every candidate buffer was discarded casewise, with no retained audio/dense vectors and no Waves load, production/Git/device edit or new reference. Source and pin checks passed after execution. This is seen-development nominal CAPI evidence only; fresh reference, actual387 native/ARM/state/UI, hardwareCPU and listening remain untested. Final pins are written after all lane writers close.
