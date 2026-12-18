# W081: constrained global dB-slew calibration

Verdict: **REJECT_NO_FEASIBLE_TRAIN_RATE**. Development eligible: **false**. One calibration experiment with 17 frozen finite rates and an unmodified infinity control.

The only fitted quantity is one global rate `1800*alpha` dB/s, with `alpha=2^(-2+k/4)`, k=0…16. W077 target calculation, first-target snap, signed bounded dB movement and exact float endpoints remain fixed. All24 W077 training streams and the same primary3 were frozen; the other224 were excluded from rate selection. Hard strict/material/clipping/mean gates apply before the >=1% ABS/RR target and stable earliest-argmin target ABS selection. The original W0771800dB/s rejection is untouched.

| k | alpha | dB/s | target ABS improvement | target RR improvement | strict | material | clips | feasible |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 00 | 0.25 | 450 | 15.5804% | 15.9025% | 4 | 9 | 0 | false |
| 01 | 0.297301779 | 535.143202 | 14.2202% | 14.5056% | 4 | 9 | 0 | false |
| 02 | 0.353553391 | 636.396103 | 12.8593% | 13.1126% | 4 | 9 | 0 | false |
| 03 | 0.420448208 | 756.806774 | 11.5492% | 11.7747% | 4 | 8 | 0 | false |
| 04 | 0.5 | 900 | 10.3226% | 10.5241% | 4 | 7 | 0 | false |
| 05 | 0.594603558 | 1070.2864 | 9.19348% | 9.37444% | 4 | 5 | 0 | false |
| 06 | 0.707106781 | 1272.79221 | 8.16961% | 8.33281% | 0 | 5 | 0 | false |
| 07 | 0.840896415 | 1513.61355 | 7.25142% | 7.39915% | 0 | 5 | 0 | false |
| 08 | 1 | 1800 | 6.42921% | 6.56419% | 0 | 3 | 0 | false |
| 09 | 1.18920712 | 2140.57281 | 5.70222% | 5.82613% | 0 | 3 | 0 | false |
| 10 | 1.41421356 | 2545.58441 | 5.06476% | 5.17878% | 0 | 2 | 0 | false |
| 11 | 1.68179283 | 3027.22709 | 4.49954% | 4.60591% | 0 | 2 | 0 | false |
| 12 | 2 | 3600 | 4.00028% | 4.10081% | 0 | 1 | 0 | false |
| 13 | 2.37841423 | 4281.14561 | 3.54558% | 3.6437% | 0 | 1 | 0 | false |
| 14 | 2.82842712 | 5091.16882 | 3.15157% | 3.24728% | 0 | 1 | 0 | false |
| 15 | 3.36358566 | 6054.45419 | 2.80291% | 2.89719% | 0 | 1 | 0 | false |
| 16 | 4 | 7200 | 2.44911% | 2.54843% | 0 | 7 | 0 | false |

Feasible rates: 0; selected: `None`. All24 infinity-control outputs and scalar records exactly reproduce accepted E056. Each finite trial covered24 full streams, 992 original named records and 2 supplemental aliases; every failure is retained in its scalar TRAIN-RESULT and per-case files.

Engineering passes for all17 finite libraries at8/44.1/48/88.2/96/192kHz: first-target/endpoints, reciprocal-rate and independent closed-form/signed-slope checks under the prospective binary64 accumulation budget, reset/empty/domain, API0 and onset17. Across rates/trials,612 initial-static baseline comparisons,306 event/block comparisons and204 reset comparisons are bit-exact. All18 libraries were prebuilt and `nm -gU` checked to export exactly the five C ABI symbols, with hidden C++ inline/weak implementations.

Reserved224/full248 correctly skipped because no feasible finite training rate; no fallback.

Candidate audio was scored and discarded casewise. No Waves/reference calls, production/worktree/Git/device changes, native387/ARM/state/UI validation, listening or fresh acceptance occurred. The current-main QuickMatch code and387-parameter wrapper must be retained during any root integration.
