# Explicit separated FMA summation in the double DF1 shelf

**Rejected after the entire fixed eight-case panel.** Static and domain checks pass, but the q2 target is missed and Soft96 gains 79 unexpected clipped channel samples plus 12 material named-window regressions. No source promotion qualifies.

This candidate changes only `include/focus/live_shelf.hpp` inside a private source-only archive of exact main `6212b59bd669743029914eb69af36bc1afd84c98`. It retains double coefficients and histories, all existing pole/zero expressions, exact-unity wire behavior and history writes, float sixth root, detector, gain curve, control smoothers, routing, geometry and version. The sole numerical change is the fixed grouping `ff=fma(b2,x2,fma(b1,x1,b0*x))`, `fb=fma(-a2,y2,-a1*y1)`, then `y=ff+fb` when the original unity branch is false. There is no reordered fallback, state-basis change, clearing, coefficient update, fitted threshold or signal FIFO.

Both original and candidate compute the same sum in exact arithmetic. Generated ARM64 assembly shows that the original compiler already uses fused operations: baseline kernel emits two `fmadd`, two `fmsub` and one `fmul`; candidate emits two `fmadd`, one `fmsub`, one `fmul` and a final `fadd`. This tests one explicit feedforward/feedback grouping, rather than merely enabling FMA. No fast-math option was used. Prior residual, modal and transported-state models have different state semantics; none is relabeled as this arithmetic result.

Before every test output, `PLAN-FREEZE.json` pinned the candidate, library, exact assembly, data, helpers, order, static tolerance, targets and gates. All 480 fixed-coefficient section/cascade rows pass normally and under ASan+UBSan. Maximum absolute difference is 2.54933851807e-10, within `1e-8+1e-8*referencePeak`; maximum fraction of that bound is 0.0026347593. Reset repetitions are bit exact and causal onsets match. All 2,925 supported/wider-domain coefficient checks pass finite coefficients and positive fixed-pole Jury margins. These fixed-coefficient checks do not prove arbitrary time-varying stability. Both sanitizer stderr files are empty.

Eight b95 baseline rerenders match the authoritative `CURRENTMAIN224-PREDICTIONS.json → predictions` arrays uint32-exactly and reproduce the saved original scalar metrics before candidate audio. All 8 full streams and 511 original named records remain, together with two supplemental prefix aliases. Processing uses fresh instances and raw128 calls shortened only at original control boundaries. No waveform alignment, gain/time/phase fit, resampling, priming, reset or clipped-sample omission occurred.

| Full stream | Main ABS | FMA grouping ABS | Unexpected clipping count |
| --- | ---: | ---: | ---: |
| speed-dev-soft-combined-r96000-q2p0 | 0.667474741408 | 0.667474745482 | 101302→101302 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.106638280741 | 0.106638280741 | 1273→1273 |
| guard-cold-soft-r044100 | 0.00105752559031 | 0.00105752559031 | 0→0 |
| auto-active-soft-manual-r096000 | 0.0490955439878 | 0.0507470487052 | 1356→1435 |
| auto-active-hard-manual-r048000 | 0.000383572190841 | 0.000383572189284 | 0→0 |
| auto-active-soft-manual-r048000 | 0.000372442319494 | 0.000372442319564 | 0→0 |
| auto-active-hard-manual-r096000 | 7.95039173033e-05 | 7.95039157995e-05 | 0→0 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.000606220849173 | 0.000606220849164 | 0→0 |

q2 ABS is essentially unchanged and slightly worse, 0.667474741408→0.667474745482; its 101,302 unexpected clipped samples remain. This fails the prospectively required ≥90% ABS reduction with zero unexpected clipping. Soft96 ABS worsens .0490955439878→.0507470487052 and unexpected clipping grows 1,356→1,435 under both .989999 and legacy .99 conventions. All 12 material original records are named windows in this Soft96 stream, including overlapping MID/SIDE, event and full-active scopes. They are correlated windows, not 12 independent cases. No baseline strict pass is lost and no supplemental prefix adds a material failure. The all8 and excludingq2 means also worsen for ABS and RR, so no full224 extension qualifies. Remaining216 cases and nested193/192,195/194,199/198,224/223 mean gates are unevaluated.

All8 raw37/raw128 comparisons are bit exact, all16 input-relative channel onsets remain unchanged, and API latency is zero. This measures audio onset separately from filter/detector timing. Independent original-index saved-array rescoring recomputes 1042 records across both models and prefix aliases, with maximum scalar difference 0. Original zero-reference/undefined-RR flags, projections and clipping counts remain exact.

Source-archive parity proves all other extracted files unchanged, including the MPC387 wrapper, 15 persistent controls, four programs, UIDFQsg, FreqHeads, statev2/8944bytes and version. This lane did not run native/ARM/state/UI runtime or CPU benchmarks. No reference-plugin load, fresh capture, hardware action, installation, app restart, production source/index change, commit, push or merge occurred. Cached data are seen development evidence, not fresh acceptance or audible identity.

`candidate.patch`, `ASSEMBLY-AUDIT.json`, `PLAN-FREEZE.json`, `BUILD.json`, `ENGINEERING-SUMMARY.json`, `RUN.json`, `SUMMARY.json`, `SOURCE-PARITY-AUDIT.json`, `SAVED-ARRAY-AUDIT.json` and final pins retain the complete fixed result. Raw arrays, binaries, compiler debug bundles and source archive stay local.
