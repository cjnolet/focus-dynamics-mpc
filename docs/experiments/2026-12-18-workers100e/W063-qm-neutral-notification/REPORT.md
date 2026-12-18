# W063: neutral Quick Match notification diagnosis and fixed-guard trial

**The primary neutral bug is fixed by the sole candidate, but this epoch is NOT qualified.** Its frozen gate required every saved native75 scalar/hash to remain exact. Twelve already-level-matched native cases now correctly preserve Output instead of applying the old bank nudge, and one unrelated live-worker display count differs. The unconditional gate therefore fails. `development_eligible=false`; no source promotion or gate waiver is claimed.

## Reproduced failure and minimal candidate

The original failing SDK case is `unchanged(rate=44100, mirror=false, kind=3)`: neutral Output moves from normalized `0.55555558204650879` to `0.55536985397338867`, physical `-0.010027885437011719 dB`. Exact W046 and W057 both reproduce it. E056 passes all 32 cases. The failures are preserved in `INITIAL-FAILURE.json`.

The fixed 65-node bank has no zero-dB node; its neighbors are -0.46875 and +0.375 dB. It interpolates amplitude with a power-derived fraction, which creates a small negative nudge on an already-level-matched stream. The SDK normalized/plain zero-dB roundtrip also leaves a tiny float gain offset, so recent input/output powers are not bit-equal and an exact-power guard cannot fix the SDK test.

The candidate adds one fixed no-op guard after all original guards and validity checks: passed Output must equal the most recently processed sanitized Output, the smoothed gain must round to the requested effective float amplitude target, and recent power difference must be at most `(2*FLT_EPSILON+FLT_EPSILON^2)*max(Pin,Pout)`. This is the power error of one float amplitude ULP, approximately 0.00000104 dB, rather than an audio matching tolerance. Reset clears the remembered Output to NaN. It was frozen before candidate output and never revised or tuned. The bank selector and all existing guards remain unchanged.

## Actual results

The original SDK notification test is byte-unmodified and passes all 32 cases normally and under ASan+UBSan. The focused test passes 24 neutral checks plus 120 new-request, unsettled-request, audible-mismatch, recent-Output-history and reset checks per build; it detects the original W057 failure. Existing engineering passes normally and under sanitizers: seven guards, six rate/partition comparisons, 64 interpolation cells, finite/reset/allocation checks and zero API latency.

W058 public results pass normally and under ASan+UBSan and exactly reproduce its saved JSON: all 72 recent checks pass, 24 reset/24 partition pairs and all guards pass, with the same 22 future-level diagnostic misses and clipping counts. W046's 72 programs/216 commands, 96 selected-Output past streams and 16 endpoint streams exactly reproduce saved state/commands/full-audio hashes, excluding only the already deleted `clip_loss` diagnostic as in W057. All W052 32 endpoint histories and 32 actual-native programs/96 commands exactly reproduce saved W057 rows, including 48,628,800 native/core channel samples.

The separately loaded actual 387-parameter native module passes its own 75 native/core audio comparisons with zero error over 103,608,300 channel samples, all 225 control/guard/notification checks, saved-state/reset behavior, and metadata/latency checks. It does **not** exactly equal saved W057:

- Twelve quiet stationary Hard-knee, Auto Gain Off cases (three rates × Mix35/100 × two patterns) account for 168 changed scalar/hash paths. All three clicks now preserve the original SDK-neutral `0.000001430511474609375 dB` instead of selecting approximately -0.00352943 dB at Mix35 or -0.01011479 dB at Mix100. The first unnecessary Output notification disappears; subsequent commands and audio hashes consequently differ. All 36 future RMS offsets move closer to zero, with maximum new absolute error below 0.000000979 dB. No clipping count changes.
- One remaining difference is `guard-r48000-g3`, first-click `display_updates: 1 -> 2`; its commands, audio, state, reset and notification gates remain unchanged. The wrapper's live worker also requests display updates, so this counter is timing-sensitive. This diagnosis does not waive the frozen exact gate.

All 169 differences remain in `EXACT-REPLAY-DIFFERENCES.json`; `NATIVE75-DIAGNOSTIC-CLASSIFICATION.json` is explicitly post-hoc diagnosis. The original runner assertion and logs remain in `EXECUTION-ERROR.json`. Root can independently define a new prospective qualification epoch for this identical source, including intended neutral no-op behavior and the display-counter limitation. This lane does not relabel its failed epoch a pass.

## W052 notification coverage correction

Compiler dependency output proves W052's notification-test compile selected its wrapper-relative E056 header `8cbee570...`, despite the candidate `-I` path, rather than W046 `b251bfd...`. The quoted wrapper-relative include takes precedence. Original W052 reports/results are untouched; this correction concerns that particular notification-test claim. W063 physically stages the unchanged test and wrapper with candidate DSP at the expected relative path, and retains both dependency proofs. Other separately staged native evidence is retained.

The audio `process` body is byte-identical after removing one float cache assignment, and that cache is read only by Quick Match. Selector, wrapper and other seven headers are unchanged. The unused-button248 render was omitted under the frozen source-proof condition; original W057 evidence remains. All 387 ordered IDs, 15 persistent controls, four programs, `FreqHeads`, `FQsg`, version505, statev2/8,944 bytes and zero API/first-signal latency are retained by the real SDK checks.

`candidate.patch` and `focused-regression.patch` are reviewable source artifacts, not accepted production changes. Source/build pins and 186 inherited dependency checks pass; no audio or dense array files were written. W046's original failed fixed numerical epoch and W052's replacement numerical review remain unchanged. No Waves, Git, production/shared worktree, device, install/restart, SDK-copy or subagent action occurred. No fresh sonic/perceptual, future-content equality or MPC CPU acceptance is claimed. Root owns full CTest integration and any further qualification.

`RESOURCE-PROTOCOL-NOTE.json` records one brief resource exception: a 0.155-second dependency-only preprocessor query overlapped both public regression runtimes. Scientific runner batches used at most two jobs; no performance or timing gate is claimed. The source/waveform/command results are unaffected.
