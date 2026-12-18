# W085 constrained raw Priority rate

Verdict: **REJECT_PROSPECTIVE_TEST**; development eligible: false; production acceptance: false. One preregistered calibration experiment with17 finite grid points and one exact control.

W084 topology is unchanged. Only the ONE global raw-Priority rate varies as1800*alpha dB/s, alpha=2^(-2+k/4), k0..16. Tilt remains instantaneous and original float normalization/endpoint order is preserved. First/discrete changes snap. This does not repeat W080/W081 transport of the whole normalized curve and adds no event-amplitude/case rules.

All18 trials measured the SAME24 training streams, each with992 original named records and2 supplemental aliases. Every nonempty root-group training intersection mean was a hard constraint, alongside strict/material/clipping/panel gates and >=1% primary3 ABS/RR with nonincreasing peak. Stable earliest finite argmin targetABS selected only among feasible trials.

| Trial | alpha | dB/s | Primary ABS gain | Primary RR gain | Strict losses | Material | Clip rises | Hard gates | Feasible |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| k00 | 0.25 | 450 | 9.754502% | 9.451800% | 4 | 0 | 0 | false | false |
| k01 | 0.297301779 | 535.143202 | 9.429009% | 9.083914% | 4 | 0 | 0 | false | false |
| k02 | 0.353553391 | 636.396103 | 8.910746% | 8.547913% | 4 | 0 | 0 | false | false |
| k03 | 0.420448208 | 756.806774 | 8.282287% | 7.918801% | 4 | 0 | 0 | false | false |
| k04 | 0.5 | 900 | 7.605074% | 7.252105% | 4 | 0 | 0 | false | false |
| k05 | 0.594603558 | 1070.2864 | 6.916434% | 6.581534% | 4 | 0 | 0 | false | false |
| k06 | 0.707106781 | 1272.79221 | 6.247507% | 5.934773% | 4 | 0 | 0 | false | false |
| k07 | 0.840896415 | 1513.61355 | 5.613665% | 5.325333% | 4 | 0 | 0 | false | false |
| k08 | 1 | 1800 | 5.023221% | 4.760287% | 4 | 0 | 0 | false | false |
| k09 | 1.18920712 | 2140.57281 | 4.482536% | 4.244807% | 0 | 0 | 0 | true | true |
| k10 | 1.41421356 | 2545.58441 | 3.992617% | 3.779247% | 0 | 0 | 0 | true | true |
| k11 | 1.68179283 | 3027.22709 | 3.554394% | 3.363859% | 0 | 0 | 0 | true | true |
| k12 | 2 | 3600 | 3.157597% | 2.989201% | 0 | 0 | 0 | true | true |
| k13 | 2.37841423 | 4281.14561 | 2.808969% | 2.660535% | 0 | 0 | 0 | true | true |
| k14 | 2.82842712 | 5091.16882 | 2.494388% | 2.364957% | 0 | 0 | 0 | true | true |
| k15 | 3.36358566 | 6054.45419 | 2.198208% | 2.088470% | 0 | 0 | 0 | true | true |
| k16 | 4 | 7200 | 1.935811% | 1.844091% | 0 | 0 | 0 | true | true |

Selected **k09**, alpha 1.189207115, rate 2140.572807dB/s. Exact source/library/patch were sealed before reserved224. Full248 verdict **REJECT_PROSPECTIVE_TEST**; strict losses 0, material records 9, clipping increases 0. The selected top-level candidate.patch is a research hunk only.

All17 finite numeric/minimal suites pass at8/44.1/48/88.2/96/192kHz with frozen operation-count budgets, raw targets, exact endpoint/normalization, first/discrete/reset/empty/domain checks, event-sample0 response, API0 and impulse onset17. All18 receive36 static,18 Tilt-only,18 variable-block and12 reset exact comparisons. Infinity reproduces all24 E056 saved audio/scalars exactly; alpha1 reproduces all24 W084 audio hashes/scalars exactly. All18 libraries expose exactly five CABI symbols with hidden C++ implementations; no coalescing ambiguity. Independent saved-scalar audit reproduces all classifications and selection.

Candidate buffers were discarded casewise; no audio files or full prediction corpus. No Waves loads, reference calls, subagents, main/source/Git/device changes. Main a880d13 QuickMatch5315 and387wrapper must be preserved: root may integrate qualified hunks only. Cached nominal-CAPI development evidence does not establish fresh/native387/ARM/state/UI/hardware/listening/sonic identity acceptance. Prior failures remain unchanged.
