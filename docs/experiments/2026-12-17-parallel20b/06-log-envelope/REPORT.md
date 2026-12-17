# Logarithmic detector envelope — rejected

Exact main `1d4bb919` was privately archived before changing only `include/focus/dynamics.hpp`. The fixed eight-stream panel completed: **8 full streams + 511 original named windows = 519 records**, all previously seen development evidence. No full224 run, reference-plugin call, hardware action or production edit occurred.

The four-manual-case mean absolute RMS error **worsens from 0.012482765604 to 0.017632638319** (delta +0.005149872715), failing the frozen requirement to improve by at least `1e-6`. There are **377 material regressions**, **0 strict-pass losses**, and 407 records with a positive delta in at least one error metric. Named strict passes rise from 60 to 74; this does not override the failed gates. Unexpected clipping in case08 rises from **1,273 to 17,200 channel samples**.

| Fixed case | Baseline ABS | Log-envelope ABS |
| --- | ---: | ---: |
| auto-active-soft-manual-r096000 | 0.0490955439878 | 0.0170984024289 |
| auto-active-hard-manual-r048000 | 0.000383572190841 | 0.018168373269 |
| auto-active-soft-manual-r048000 | 0.000372442319494 | 0.0170521876291 |
| auto-active-hard-manual-r096000 | 7.95039173033e-05 | 0.0182115899489 |
| speed-dev-soft-combined-r96000-q2p0 | 0.667474741408 | 0.106747225896 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.106638280741 | 0.303321671354 |
| guard-cold-soft-r044100 | 0.00105752559031 | 0.00259481812724 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.000606220849173 | 0.000449696778314 |

Soft96 and q2 improve, but the other three manual cases regress sharply. The eight-case aggregate ABS/RR/peak means improve because q2 is large; excluding q2, ABS and RR means worsen. Full224 and the original nested193/192,195/194,199/198,224/223 means remain untested because the necessary panel failed. No sonic or audible identity is established.

The case08 first480 stereo window improves (RR 0.036800200075 → 0.016209890899; peak 0.273612357676 → 0.132736161351), while its full stream regresses. The coldSoft44.1 first882 stereo window worsens (RR 0.009084616450 → 0.132327561248; peak 0.002128787339 → 0.027191996574). All original windows and correlated aliases were retained, including both case08 labels for [0,480]; 377 counts records, not independent observations.

## Fixed equations and static/step behavior

`I = abs(existingAnalysis(mid))*existingDetectorScale`; `T = log(max(I,1e-30))`; `L0 = log(1e-30)`; `c` selects the unchanged attack coefficient when `T > L`, otherwise the unchanged release coefficient; `L += (T-L)*c`; `energy = exp(L)`. No extra time constant or coefficient sweep was used. Threshold, gain law, curve, bounded Knee, root, audio shelves, master gain and Mix source remain unchanged.

For constant input and a fixed branch, `L[n] = T + (L[-1]-T)*(1-c)^(n+1)` and `E[n] = exp(T)*exp((L[-1]-T)*(1-c)^(n+1))`. Thus the amplitude moves geometrically toward `max(I,1e-30)`, and its static equilibrium above the floor matches the old amplitude detector. Silence approaches the existing `1e-30` denominator floor rather than zero. This differs from prior amplitude, RMS, cascaded and parallel-envelope variants; hashes of four prior sources are retained in the manifest.

## Engineering and reproducibility

All checks pass: 163,840 analytic step samples (maximum energy error 1.02e-15; log-state closed-form error 3.98e-13; exact recurrence), 140 static fixed points (maximum absolute error 8.48e-22), 320 reset-band checks, 16 bit-exact block comparisons at 1/37/128/512/irregular frames, four-rate reset replay, and 12 active/bypass/Mix0 onset checks with zero added samples and zero reported latency. The process-allocation counter records zero. The prospective static/step absolute tolerance is `1e-8`; there is no internal-unity exactness veto.

Cached baseline full/named scalars recompute exactly before candidate scoring. An additive saved-array audit independently re-scores all 519 saved candidate records and reproduces the summary exactly, preserving zero-energy and undefined-RR flags. All source/library/helper/input/reference/baseline pins reverify. MPC/plugin/UI metadata are unchanged, retaining the 387-parameter/state contract. Native387, ARM, sanitizers and fresh acceptance were not rerun for this rejected core hypothesis.

`PLAN-FREEZE.json` pins the model, library, data, witness order and gates before candidate outputs. `SOURCE.patch` contains the sole source delta; `RUN.json`, `SUMMARY.json`, `FINAL-REVIEW.json`, `ENGINEERING.json` and `SAVED-ARRAY-AUDIT.json` retain the scalar evidence and all failures. Dense arrays, archive and binaries remain private.

Reporting note: the immutable JSON gate key ending `1e6` omits a minus sign in its label. The frozen prose and numerical implementation both use `1e-6`; the gate was not changed.
