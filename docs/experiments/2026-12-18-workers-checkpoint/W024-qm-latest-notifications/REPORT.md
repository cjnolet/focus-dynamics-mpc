# W024: latest-state deferred Quick Match notifications

**DEVELOPMENT_WRAPPER_ONLY_ELIGIBLE_PENDING_INDEPENDENT_ROOT_REVIEW**. New wrapper-only notification design, pending independent root acceptance. All eight current-main24b E056 DSP headers remain byte-identical; W008 DSP is excluded. No sonic improvement or IDX-button/audio identity claim, fresh reference load, production/Git/SDK/device change occurred.

`candidate.patch` retains the original `set(Output,p.output)` mapping. After setting Output and clearing Quick Match, the audio caller release-ORs a lock-free uint32 bitmask: Reset and sticky OutputChanged. The existing joined33ms worker acquire-exchanges those bits. For Output it calls the unchanged SDK helper, which reads the latest stored normalized Output in its host-call argument. For Reset it explicitly sends0 only when the current Quick Match getter is0. A newer pinned1 skips an old reset and is consumed/notified by a later audio block. Repeated events coalesce; per-click callback counts are not promised.

The Output getter load is the payload readpoint; the reset guard load is reset-eligibility readpoint. Neither is an atomic transaction with later host writes or callbacks. Concurrent later getters may legitimately differ, and an arbitrary concurrent mirroring policy is not certified. The controlled laterB/pinned1 sequences do test mirroring through the real setter. Quiescent final callbacks and getters must agree exactly.

Normal, ASan+UBSan and TSan all pass with empty sanitizer stderr. EACH run checks16 publishA(-3dB) -> newer host-writeB/state-restoreB(+9dB) sequences (passive and reflecting hosts,4rates),8 oldReset0 -> newQuickMatch1 -> drain sequences,120 forced20-publication batches,7200 concurrent128-frame audio blocks,36 serialized state restores,60 real joined-worker burst clicks and15 joined close cycles. There are0 audio-thread wrapper hostcalls/allocations and0 callbacks after close. Existing SDK GetTime queries are counted separately. ASan leak checking is disabled because unsupported here; address/undefined/thread checks remain active.

All later-getter divergences are retained individually in per-variant stdout: normal 871, ASan+UBSan 132, TSan 6024. They are source-backed latest-at-readpoint observations, not historical snapshot validation or a later-getter equality promise. Reset skips during the intentional writer flood are retained, with final settled consumption/reset required.

Actual native suite:75 cases,225 clicks,103,608,300 compared channel samples,max error0,mismatches0. All75 full audio hashes and225 clicked Output values exactly match a fresh current-E056 native baseline. Candidate emits 144 Output callbacks for 144 changed clicks and225 exact0 resets; baseline emits0/0. State recall/reset,24 fixed/out-of-place versus irregular/in-place pairs,387 ordered IDs,15 persistent controls,4 programs/names,FQsg/FreqHeads/version505,statev2/8944bytes,API and neutral onset0 pass. SDK native/ARM32/ARM64 builds and uint32 always-lockfree assertions pass, validate0errors/0warnings. Source-only builds use --no-ui; no UI/runtime/hardware acceptance is implied.

Existing current-E056 stationary first/third level checks pass 60/96 (same baseline count),max error 0.718065741dB; every error is exactly baseline. These are retained DSP diagnostics, not a new wrapper gate or a claim that Quick Match matching is fixed. Strong limiting and requested guards remain in all75 cases without omitted samples.

Prior20c06 retains its original rejected combined TSan gate and unclassified failed subcondition. W017 retains its stale-snapshot ownership rejection. W024 is distinguished prospectively by latest getter Output plus the new exact0/live-trigger guard; the former rejected report is not relabeled. Initial outer1s timeout interrupted the first compile before any scientific result; original empty logs and additive recovery freeze remain. No candidate/harness/plan edits followed the freeze.

- all_eight_E056_DSP_headers_unchanged: PASS
- wrapper_only: PASS
- focused_normal: PASS
- focused_asan_ubsan: PASS
- focused_tsan: PASS
- all16_laterB_sequences_preserveB: PASS
- all8_pending_newclick_sequences_preserve1: PASS
- all120_sticky_latest_coalescing_batches: PASS
- stress_7200blocks36states: PASS
- actualworker_lifecycle: PASS
- audio_no_hostcalls_allocations: PASS
- sdk_native_arm32_arm64_lockfree: PASS
- sdk_validate_zero_errors_warnings: PASS
- metadata: PASS
- exact75cases225clicks: PASS
- native_core_audio_bitexact: PASS
- clicked_output_core_mapping_exact: PASS
- all75_audio_hashes_exact_current_E056_native: PASS
- all225_clicked_Output_values_exact_current_E056_native: PASS
- only_output_changes_button_clears: PASS
- state_recall_reset: PASS
- API_neutral_onset0: PASS
- fixed_variable_inplace: PASS
- changed_Output_notifications: PASS
- all225_reset_exact0_notifications: PASS

No fresh IDX-button/reference, all224 replay, listening, MPC CPU/roundtrip, device UI or arbitrary concurrent mirroring acceptance was performed. Root owns independent review and any wrapper-only promotion. Audio existed only in scratch buffers; no audio arrays/files/corpus are retained.
