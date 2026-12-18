# W052: independent new qualification epoch for exact W046

**The exact W046 always-bank candidate passes this new, scoped recent-level qualification. Root review is still required.** No model was added or tuned. W046's original `development_eligible=false`, its failed fixed numerical gate, and all 16 original flags remain unchanged. This result concerns Quick Match's recent-level estimate and integration safety; it does not establish IDX's button algorithm, future-level equality, or sonic identity.

The new plan was frozen before candidate output as SHA256 `d1e76d7f378e0fc1019ab99b50a7185f37969a073b2bcbd60f9066bfddb83f1d`. Candidate `dynamics.hpp` is exactly `b251bfd60661a45092b06a14e023cc822e6fa1cc53b8f983bf8d5d45b1abbc33`. The other seven headers are byte-identical to current production. The compiled wrapper is the exact source from merged main `8dcd8399369bc1130ed9a6d25e66e0d51d0cc7d0`, SHA256 `c76266d551e04671d53247b192f11d937250cceadd8353c4028b723d3e56317f`. The older W036 wrapper was not transplanted. Its inherited probe's vendor-name pointer comparison was changed to `strcmp` before freezing; production code was untouched.

## Independent numerical review

W052 independently reviewed W049's three-operation raw recurrence bound and nonnegative block-reduction bound. The raw update's local error is at most `d*S`, with `d=u+(1+u)*gamma(2)*alpha`; the convex recurrence yields `S=P/(1-d/alpha)`. The closed reducer uses its separately certified nonnegative coefficients and `gamma(2*n+16)` arithmetic budget. Contractivity supplies a finite state/error invariant for every allowed block length. FMA introduces no more rounding than the three-operation bound. The coefficient certificates cover the actual rates and vector/scalar exponent contexts.

This review rebuilt a separate C++ reducer and detected **all 33 deliberately incorrect coefficient/index controls**. It recomputed **4,752 Decimal scalar inequalities** from W049's saved results without importing its reducer/helper. It then applied the a priori coefficient/rate/power-ceiling bound to **all 168 W046 stream summaries**. All pass, while all 16 original fixed-`1e-12` flags remain recorded. The power ceiling derives from raw input/output peaks, independently of observed reducer disagreement. This is a numerical validation budget, not an audio-matching tolerance or fitted parameter. See `NUMERICAL-REVIEW.json` and `numerical_review.py`.

The new epoch changes only that reducer-agreement validation rule. Every W046 functional matching gate, E056 pass-preservation rule, waveform gate, and engineering requirement remains. The original failed experiment is not relabelled a pass.

## Deferred qualification now completed

| Check | Result |
| --- | ---: |
| Original W036 32 programs, three recent-level clicks each | 96 / 96 pass |
| Maximum absolute recent error on those programs | 0.006757847 dB |
| Actual 387-parameter wrapper / core channel samples | 48,628,800, bit-exact |
| Requested Output / native stored Output targets | 96 / 96 exact |
| Output-only mutation, trigger reset, deferred callbacks | 96 / 96 pass |
| Current E056 button-unused waveform hashes | 248 / 248 exact |
| Normal and ASan+UBSan fixed bank engineering | Both pass |
| Current-main notification ownership regression | 32 cases per normal/sanitized build pass |
| SDK native, ARM32, ARM64 builds | All pass |
| Separately loaded native module / core programs | 75 / 75 bit-exact |
| Native-module click targets/guards/notifications | 225 / 225 pass |
| Native-module compared channel samples | 103,608,300, zero error |
| Independent standard-library scalar/source audit | 661 checks pass |

The fixed engineering test checks seven unchanged guards, six rate/partition comparisons, all 64 bank interpolation cells, reset of moments/bank state, zero process/click/reset allocations, and zero reported API latency, normally and under ASan+UBSan. The unused analytic 675-fixture selected-output test is not applicable to an always-bank selector and was not run or claimed. W031's bank-arithmetic oracle evidence is inherited through exact unchanged bank update arithmetic; it is not counted as a fresh W052 oracle run.

The 32-program panel uses its original procedural inputs, seeds, actual exposed controls, Input Gain, clicks at 5/7/9 seconds, raw 128-frame calls and event boundaries. Both legal Output endpoints were independently completed before any button run. Each selected Output was replayed constantly from reset through the original click boundary in a fresh core, with an independent raw-float power EMA. Only scratch/casewise memory was used. No audio or sample-vector files were created.

The separately loaded 75-case SDK module also preserves state recall, state-load/resume reset audio, requested guards, Output-only mutation and explicit-zero trigger notifications. The combined new native/core comparison coverage is **152,237,100 channel samples**; the earlier W046 88,704,000-sample comparison remains inherited evidence and is not recounted as new.

All 387 ordered parameter IDs, 15 persistent controls, four programs, UID `FQsg`, `FreqHeads`, version 505, state v2/8,944 bytes, and reported zero API latency remain. ARM builds verify compilation and metadata, not hardware execution or MPC CPU performance. Audio onset/roundtrip was not newly measured here; the button-unused waveforms are bit-exact at their original fixed frame indices and the source introduces no FIFO or audio delay.

## Future-level limits remain

All 24 original W046 control-history past checks pass, and no accepted E056 past or first/third future pass is lost on that history panel. However, **all eight history first-future windows still fail**. In particular, W046 loses two first-future passes from unaccepted W031 after Auto Gain changes: `+4.283610459` and `+0.440155325` dB, compared with W031's approximately `-0.017264321` dB. W031 is not the accepted E056 baseline; these distinctions are retained explicitly rather than conflated.

The newly run 32-program panel has **93/96 future passes**, with these three diagnostic misses:

| Program | Click | Future output minus input |
| --- | ---: | ---: |
| recent-04-r44100-m81-s0-a0 | 1 | +0.106058963 dB |
| recent-23-r88200-m81-s1-a1 | 3 | -0.128608847 dB |
| recent-30-r96000-m81-s1-a0 | 3 | -0.127902330 dB |

All future samples and both `>=.989999`/legacy `>=.99` clipped-channel counts are retained. The first listed window has 39 clipped channel samples; the other two have none. Original W031 strong-burst future misses and Threshold-change diagnostics remain in the pinned W046 context. A recent-history estimate cannot be advertised as a future-content guarantee.

## Recommendation and integration boundaries

Recommend independent root review of the exact candidate as a **scoped Quick Match recent-level improvement**, preserving the current-main notification wrapper. `candidate.patch` is the full change against accepted E056 DSP; `always-bank-only.patch` is only the selector change against W031. Do not apply both patches to the same base. The exact candidate header hash above is authoritative. The pending W039 public regression can be retained after running it against this exact candidate, but its documentation must be updated for the history-aware selection and the retained future limitations. That public regression/full repository CTest integration was not performed in W052.

The existing W031 local Mac benchmark reported about 1.3914x processing time versus E056. W052 did not remeasure CPU or certify MPC suitability. The per-sample bank arithmetic is unchanged from W031; changing selection authority does not remove that bank cost. No performance or audible-similarity percentage follows from this result.

`INDEPENDENT-SCALAR-AUDIT.json` independently re-reduces recent/future dB errors, endpoint reachability, clipping bounds, native/core coverage, source pins, and E056-versus-W031 pass losses using only the standard library. It imports no DSP or original result reducer and performs no new audio render. Normal/sanitized commands and original stdout/stderr are retained.

No production/shared worktree/index, Git history, device, global plugin, reference host, UI source or version was changed. No Waves load, new reference capture, install, restart, listening/ABX, vendor-button acceptance or sonic/audible identity claim occurred. Final source promotion, full repository integration, and any hardware acceptance remain root-owned.
