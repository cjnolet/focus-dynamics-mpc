# Wet-path clipping before Mix

**Rejected after the complete89-case fixed panel.** Moving a copy of the existing ceiling before Mix loses known strict matches and worsens the predeclared mixed/high-gain target. Lower broad-panel averages do not override those failures.

Only one line of `include/focus/dynamics.hpp` changes in a source-only archive of exact main `6212b59bd669743029914eb69af36bc1afd84c98`: `wetLimited=clamp(gain*wet,-.99,.99)` before the existing dry blend, followed by the unchanged outer clamp. Equivalently, `y=clamp(input+blend*(clamp(gain*wet,-.99,.99)-input),-.99,.99)`. All pole/zero coefficients, state realizations, approximate roots, detector, band gains, controls,20ms gain/Mix smoothing, Bypass, meters and0.99 ceiling remain unchanged. There is no new FIFO, lookahead, smoothing or reset.

In real arithmetic the candidate matches the original expression at exact blend0 or1. Its intended difference is a wet signal over the ceiling at partial or transitioning Mix. Those endpoint facts do not require bit-identical double cancellation in every dynamic float stream; actual differences are retained. This is a routing hypothesis, not an inferred IDX architecture. Prior state/envelope/control trials are not relabeled.

The implementation passes19984 independent routing checks normally and under ASan+UBSan. Antiphase inputs cancel the MID detector exactly, so every band gain remains1 and each shelf is unity; an independently written nested min/max oracle uses the actual gain/blend states to isolate routing. The grid covers four rates, nine signed/over-unity/zero input levels, five Output values, five Mix values and both Bypass requests, plus4096 actual evolving partial-Mix/high-gain samples per rate. Maximum stored-float routing error is0; finite, defined-onset and0 API-latency checks pass. Unchanged gain conversion is observed, not reimplemented or fitted.

The panel was selected prospectively from physical controls and case names, with common8 first and inventory order thereafter: any Mix<100, Bypass, positive Output, or name containing `output|mix|bypass|limiting|clip`. This yields89 full streams and1816 original named windows, plus the two fixed first480/882 prefix aliases. Thirty-three mixed/high-gain cases form the target, selected without reference/output inspection. Their mean RR had to improve by at least1%, with nonincreasing ABS, while every charter gate remained mandatory. Sources, libraries, all224 inputs/references/normative b95 predictions, order and gates were pinned before numerical outputs.

All89 b95 rerenders first match the normative prediction mapping uint32 exactly and reproduce saved scalars. Processing then retains fresh cores, raw128 calls shortened only at real original boundaries, all original controls/projections/windows, zero-reference and undefined-RR flags and all clipped samples. There is no alignment, resampling, priming or gain/time/phase fit.

| Representative full stream | Main ABS | Wet-limited ABS | Unexpected clipping count |
| --- | ---: | ---: | ---: |
| speed-dev-soft-combined-r96000-q2p0 | 0.66747474141 | 0.42566772202 | 101302→0 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.10663828074 | 0.1319592306 | 1273→436 |
| live-high-output-m37-r48000 | 1.0170325481e-06 | 0.29969311878 | 0→0 |
| heldout-control-03-output-clip-r96000 | 3.3506390456e-06 | 0.17920506682 | 0→0 |
| heldout-control-04-bypass-mix0-overunity-r48000 | 0 | 0 | 0→0 |
| fresh-knee09-limiting-mixed-guard-r96000 | 0.1354511699 | 0.14648174253 | 4292→891 |
| guard-auto-soft-r192000 | 0.19225523904 | 0.20420724591 | 3418→820 |

The target fails: mean RR 0.141112138659→0.156160489967, and mean ABS 0.0237969841713→0.0397117828958. There are8 original strict losses, concentrated in high-output Mix37 and the heldout Output-clipping case. There are118 original material records plus one supplemental prefix alias, and no case increases unexpected clipping COUNT under either convention. Correlated aliases are retained, not counted as independent physical failures. Removing clipping cannot alone certify a better match: the high-output Mix37 reference was already a strict match before this routing change.

Both whole-panel mean groups improve, including the group excluding q2, but target and per-record gates reject the candidate. Full224 and its nested193/192,195/194,199/198,224/223 means are unevaluated. Exactly74 of the89 full candidate streams remain uint32 exact to baseline. All89 raw37/raw128 comparisons pass bit exactly. All defined input-relative channel onsets and measured/reported core latency remain0; detector/filter timing is separate.

Independent original-index saved-array rescoring verifies3814 full/named/prefix metric records across both models, with maximum scalar delta0; clipping counts and zero-reference flags are recomputed. Archive parity proves every archived source path except the stated header unchanged. The387 ordered native IDs,15 persistent controls,4 programs,UIDFQsg,statev2/8944bytes,FreqHeads,version,UI and wrappers are preserved by source only. Native/ARM/state/UI runtime, CPU and hardware were not tested.

`PLAN-FREEZE.json`, `BUILD.json`, `ENGINEERING-SUMMARY.json`, `RUN.json`, `SUMMARY.json`, `candidate.patch`, source and independent saved-array audits retain the evidence. No model variant, later target adjustment, reference-plugin load, new capture, device/install/restart, production source/index, Git or remote change occurred. All data are previously seen development evidence; no vendor architecture, fresh acceptance or audible identity is established. Arrays, binaries and source archives stay private. Final pins are sealed after all log/result writers close.
