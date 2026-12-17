# Binary32 DF1 shelf arithmetic

Rejected at numerical engineering and in the complete eight-stream diagnostic. Narrowing the existing shelf coefficients and histories to float destabilizes sampled quantized denominators and increases several large sonic errors. No production change qualifies.

The one private candidate uses exact main `6212b59bd669743029914eb69af36bc1afd84c98`. Only `include/focus/live_shelf.hpp` differs; all other 108 archived source paths match. This retains the original DF1 realization and exact-unity wire predicate. It differs from prior double-bandgain/root experiments, which changed detector gain/root precision, and prior modal/residual/DF2/TPT experiments, which changed state realization. Those earlier failures remain unchanged. This tests a drop-in arithmetic simplification of FOCUS; no conclusion about the vendor's internal precision follows.

Existing double zero, damping, pole and denominator expressions form each coefficient. Each finished a/b coefficient is then cast to binary32, and all four per-channel input/output histories become binary32. `xf=float(x)` enters the original float-operand recurrence in its original expression order, using the default Clang contraction behavior without fast-math or an explicit FMA override. Its float result is promoted back to double at section output. At exact `ratio==1`, the external return remains original double x; float histories still advance from xf. All float root, analysis, band-gain, global makeup/output, Mix, limiter, control and geometry code remains unchanged. No fallback, stability clamp, threshold, sweep, reset trick or signal delay was added.

The prospective freeze preceded every numerical output. All480 fixed-transfer comparisons completed normally and under ASan+UBSan; 176 fail the fixed `1e-8+1e-8*reference_peak` bound. All static arrays remain finite and reset repetitions/onsets match. Maximum absolute discrepancy is 2.46239701723, maximum discrepancy/reference-peak 0.329230177933. These large differences cannot be described solely as a small rounding difference hidden by an overly tight bound.

Of2025 quantized-denominator Jury/pole checks, 289 fail strict stability; 124 lie within the supported root bounds rather than the two wider stress ratios. Maximum pole radius is 1.00024408103, and minimum Jury margin is -5.96046447754e-08. Maximum coefficient quantization error is only 5.95908180578e-08, illustrating sensitivity near a unit pole. This is sampled numerical evidence for this realization, not a proof about every time-varying trajectory. Normal and sanitized engineering JSON agree exactly and sanitizer stderr is empty. Numerical failure is retained even though the harness itself exits successfully to permit the declared diagnostic.

As frozen, all eight cached streams were attempted despite engineering rejection. All are finite, complete and scored; no nonfinite repair or sample omission occurred. The b95 baseline renders and saved scalar/counts reproduce exactly before candidate scoring, using only the normative `CURRENTMAIN224-PREDICTIONS.json` mapping. All8full+511named original records and two supplemental aliases remain. Independent saved-array rescoring repeats 519 original records per model plus both prefixes with maximum scalar delta 0.

| Full stream | Baseline ABS | Float ABS | Unexpected clip count |
| --- | ---: | ---: | ---: |
| speed-dev-soft-combined-r96000-q2p0 | 0.667474741408 | 0.74684831411 | 101302 → 127844 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.106638280741 | 0.106637582632 | 1273 → 1271 |
| guard-cold-soft-r044100 | 0.00105752559031 | 0.00105784526999 | 0 → 0 |
| auto-active-soft-manual-r096000 | 0.0490955439878 | 0.135914719289 | 1356 → 10523 |
| auto-active-hard-manual-r048000 | 0.000383572190841 | 0.000383572156203 | 0 → 0 |
| auto-active-soft-manual-r048000 | 0.000372442319494 | 0.0151232388775 | 0 → 49 |
| auto-active-hard-manual-r096000 | 7.95039173033e-05 | 7.95039127868e-05 | 0 → 0 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.000606220849173 | 0.000606077263773 | 0 → 0 |

There are 0 strict losses, 168 original material-regression records and 0 supplemental material aliases. Correlated original windows remain records, not independent cases. Unexpected clipping count rises in 3 cases under both .989999 and legacy .99 conventions; all counts and failed windows remain in RUN/SUMMARY. The q2 target fails, and both all-eight and excluding-q2 mean ABS/RR worsen. A small improvement in one stream cannot override those failures.

All eight block37-versus128 comparisons and fresh-instance repeats are bit exact. All16 measured input/baseline/candidate channel onsets agree, and all API latency readings remain zero. No FIFO or waveform time/gain/phase fit was introduced; filter and detector timing remain separate from signal onset. Full224 continuation was not earned: the remaining216 streams and all nested193/192,195/194,199/198,224/223 mean gates remain unevaluated.

The unchanged wrapper preserves source for387 ordered IDs,15 persistent controls, four programs, UIDFQsg, FreqHeads and statev2/8944bytes. Native/ARM execution, CPU and hardware checks were not run for this rejected candidate. No Waves load/capture, production source/index edit, device, install, restart, external message or Git action occurred. All reference data are already seen development evidence, with no fresh acceptance, listening or audible-identity claim.

FREEZE, candidate.patch, ENGINEERING, BASELINE-VERIFICATION, RUN, BLOCK-RESET, SAVED-ARRAY-AUDIT, SOURCE-PARITY-AUDIT, SUMMARY and final pins retain the evidence. Arrays, source archives, binaries and reference media remain private.
