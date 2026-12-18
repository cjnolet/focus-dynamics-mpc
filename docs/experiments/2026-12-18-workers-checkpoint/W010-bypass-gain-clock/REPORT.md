# W010: continuous gain state with bypass-held target

Rejected for promotion. The one frozen global target-latch model repairs W007's rapid Output-history reversal and preserves its Mix improvements in all ten mechanism programs. It then fails the frozen current-main19 panel on one strong-limiting event, with increased error and 469 additional unexpectedly clipped channel samples. No fallback or full248 run followed.

The hypothesis changes what Bypass holds. A scalar `heldGainTarget`, reset to unity, accepts the ordinary Output+AutoGain target only while active. The existing 20ms linear-gain smoother keeps running toward that target on every sample, including Bypass. The ordinary 20ms Mix state targets zero during Bypass, and its square is the effective bypass blend; active blend remains unsquared. This retains W007's Mix law and replaces its rejected whole-state gain freeze. No fitted parameter, audio FIFO, audio delay, sample staging or allocation was introduced. Only lane-local current-E056 source was changed.

The source-independent48k descriptor motivates the distinction: after23.25ms active at Output-15dB, segment04 spends40.25ms bypassed at unchanged Output. Continued gain motion toward the prior active request explains why freezing the state failed on leave. This motivated one model before candidate output; it is not proof of the vendor's internal architecture.

| Program | Current E056 RR | W010 RR |
| --- | ---: | ---: |
| w002-bypass-r048000-m17 | 0.00830268575 | 6.9103271e-07 |
| w002-bypass-r048000-m63 | 0.0115925792 | 1.48215911e-06 |
| w002-bypass-r048000-m100 | 0.00494898519 | 1.93821663e-06 |
| w002-bypass-r048000-mix-history | 0.00677663055 | 1.1991806e-06 |
| w002-bypass-r048000-output-history | 0.0224356958 | 3.57308121e-06 |
| w002-bypass-r096000-m17 | 0.00831662304 | 1.61675793e-06 |
| w002-bypass-r096000-m63 | 0.0116075238 | 3.39243835e-06 |
| w002-bypass-r096000-m100 | 0.00492595681 | 4.19288288e-06 |
| w002-bypass-r096000-mix-history | 0.00678649667 | 2.65905292e-06 |
| w002-bypass-r096000-output-history | 0.02245884 | 8.0601731e-06 |

All375 full/named records at48k and all375 at the conditionally released96k rate pass the original strict/material/clipping gates. The five-program meanRR is .0108113153→.00000177673405 at48k and .0108190881→.00000398426104 at96k. MeanABS is .000268473796→4.56122703e-8 and .000268665069→1.02150834e-7 respectively. W007's six segment05 material aliases become strict passes. W007 remains a separately rejected experiment.

The current-main19 panel has zero strict losses but one material record in `fresh-knee09-limiting-mixed-guard-r96000`, `control-3-post20ms`, bounds184992..186912. RR grows .3162141068→.3807753624 and peak error .469323501→.594745427. Unexpected clipping at both .989999 and .99 grows4292→4761 channel samples. This event enters Bypass while simultaneously changing Output18.4→-5.6, Auto→Manual, Mix58→14 and other compression/curve controls. The old high gain target persists in this candidate; the experiment does not isolate which simultaneous request the reference honors at that edge. The panel means improve slightly, which does not override the explicit event and clipping failures. The frozen current-main target `live-bypass-steps-r48000` is unchanged and also fails its>=1percent improvement requirement. The predeclared gate therefore stops coverage at19;248 is not tested.

Engineering passes: existing core, control and stability tests normally and under ASan+UBSan, ten finite mechanism streams, twenty bit-exact block1/37 comparisons against128, zero API latency at every original control event. No native387/ARM/UI/state/hardware/listening test was run. No new reference/plugin load, Git/device/production/wrapper change or candidate audio file was made.

`PLAN-FREEZE.json`, exact source patch, candidate source/build freeze and library preceded every scientific candidate output. `ORACLE-EXECUTION-FREEZE.json` records conditional rate release; `SCORER-PLAN.json` was frozen before the mechanism run. All ten full waveforms and named windows are scored without per-case gain/time/phase fitting, alignment, resets, masks or clipped-sample omission; only scalar metrics and output hashes remain. Licensed source data stay in their existing read-only locations. The capturehost's all12-setter delivery is still a confound; changed-onlysetter tests are root-only and unexecuted here.

Next tests are identification rather than a fallback patch: separate simultaneous entering-Bypass Output/AutoGain/Mix changes from edits one sample before and after, with a preexisting gain ramp; compare changed-only setter delivery; then separate MID/SIDE and strong-limiting behavior. Root has reserved distinct all-wet-parameter target-latch and nested-ceiling lanes; neither was tested here. Every successor must retain this failure and rerun both rates plus the limiting guard before broader regression and genuinely fresh acceptance. See RESULT.json for exact next-test definitions, coverage and limits.

A finalization-only reporting assertion initially counted seven segment05 aliases while expecting the six that had actually failed W007; the extra alias was first1ms. The original finalizer and exact error are retained. The corrected report selects the six labels from W007's sealed material-regression list. No waveform, model, gate, decision or scientific runner was changed by this reporting correction.
