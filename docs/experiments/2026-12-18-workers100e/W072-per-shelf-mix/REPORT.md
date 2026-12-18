# W072: whole-BW6-shelf parallel Mix

**REJECT_ORIGINAL_POLE_WHOLE_BW6_SHELF_MIX**. One frozen global model, no retune or fallback. Cached development evidence only; no production acceptance or vendor-internal identification.

Mix m tracks the clamped Mix request with the independent event-sample20ms one-pole. Outer Bypass q enters in10ms and leaves in20ms, preserving first-call Bypass initialization. With original g: master=(1-m)+m*g and w=m*g/master. Each of15 original BW6 shelves first runs all3SOS with its original raw poles, then returns u+w*(H_BW6(u)-u). This differs from W069, which interpolated after every one of45SOS. Top=(1-w)+w*rawBand.back; internal=master*top*mixedCascade; output=clip(input+q*(internal-input)). At w1 use direct original filtered output. Exact m1 preserves original cascade/top/output arithmetic. Exact m0 is wire, while all raw filter states advance. No detector change, band/pole morph, fitted gain/time, FIFO or delay.

Novelty was checked against scoped prior reports. W060/W066 reject shared-wet linear Mix in Auto/Manual; W064/W067 change effective bands/poles; W069 mixes45individual sections. This trial mixes15whole sixth-order shelves, retaining the same raw filter coefficients. Source/library/scripts/data/equations/order/targets/gates were frozen before scientific outputs.

The unchanged51-stream default+fast+34partial-Mix/Auto panel requires at least1% lower target whole-stream ABS and RR means and nonincreasing peak. All strict/material/clipping/panel/nested rules remain.

| Whole-stream mean | E056 | W072 |
| --- | ---: | ---: |
| Target ABS | 0.0275604228516 | 0.0537237544049 |
| Target RR | 0.0857542005389 | 0.168159938965 |
| Target peak | 0.512783602947 | 0.694928712118 |
| Panel ABS | 0.0203749006047 | 0.0380183150004 |
| Panel RR | 0.0914343297974 | 0.150011977355 |
| Panel peak | 0.366758645201 | 0.488206082601 |

Primary target pass: False; panel regression pass: False. Coverage: 51 full, 2072 original named, 2 supplemental aliases; 2125 overlapping records. Of 288 baseline strict records, 56 are lost. Material regressions: 595; clipping increases: 12 unique cases/24 conventions. Invalid renders: 0. All 44 zero-reference and 834 positive-delta records remain. Exact failure lists are in science/RESULT.json; means waive no failures.

Minimal engineering: 216 static control rows/648 complex-response checks over8/44.1/48/88.2/96/192kHz. Independent raw shelf response is the product of three full B/A numerators; each whole mixed shelf is (1-w)+w*H_BW6. The separately reconstructed residual implementation is1+w*(product(1+R/A)-1). A prospective128eps section coefficient/complex bound,32eps whole-shelf mix bound and product propagation include denominator conditioning. Max error 7.70405875e-11; max budget fraction 0.00171789959. Event-sample prediction allows float32 storage rounding; max error 7.44794301e-09. No unjustified independent binary64 exactness predicate.

Also pass: 18 block partitions, 6 reset replays, 6 zero calls, finite/domain/neutral checks, 768 exact-m0 wire samples with all3SOS histories matching independent raw shelf replays, 24576 paired Mix/Bypass updates retaining identical raw bands/detectors/coefficients/histories, six input-relative onset/API0 checks. Independent Mix recurrence bound is8eps*(n+1). Exact full-wet identity: 14 cached streams/5793774 channel samples including Bypass, plus12procedural streams/196608 channel samples. Canonicalq2 is actualMix63 and not an identity case; RR 0.220600723414→0.387745964879, unexpected clips 0.

Eight cached partial-Mix63 Auto/Manual probes plus eight pairedMix100 diagnostics preserve full+nine named stereo windows, without an extra oracle call. They cannot waive panel failures.

| Mix63 probe | E056 RR | W072 RR |
| --- | ---: | ---: |
| w038-hard-auto-r048000 | 0.114228289 | 0.507709337 |
| w038-soft-auto-r048000 | 0.104946434 | 0.46056575 |
| w038-hard-auto-r096000 | 0.115717725 | 0.507724881 |
| w038-soft-auto-r096000 | 0.105467093 | 0.460944027 |
| w038-hard-manual-r048000 | 0.0540240802 | 0.29537696 |
| w038-soft-manual-r048000 | 0.0450655726 | 0.247228336 |
| w038-hard-manual-r096000 | 0.0545100341 | 0.295080361 |
| w038-soft-manual-r096000 | 0.0452339679 | 0.247351526 |

All8Mix100 diagnostics bit-exact. Diagnostic flags: 0 strict losses/72 material/0 clipping entries; 160 overlapping stereo records retained.

Only W072 was written. No Waves loads/new captures, Git/production/device changes, saved candidate audio, corpus materialization or subagents. Full248 is conditional; extended ARM/native work is skipped after rejection. Existing-main QuickMatch meter compatibility, actual387/ARM/state/UI, fresh acceptance, MPC CPU, listening and audible identity are separate. API/first-signal0 does not remove causal filter/envelope phase or host/hardware latency.
