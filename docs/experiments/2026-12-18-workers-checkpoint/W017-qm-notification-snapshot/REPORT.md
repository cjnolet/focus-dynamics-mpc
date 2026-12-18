# W017: deferred Quick Match value snapshot notifications

**DEVELOPMENT_WORKFLOW_ENGINEERING_QUALIFIER_REQUIRES_ROOT_REVIEW**. This is a NEW fixed wrapper algorithm and a local workflow/engineering qualifier, pending root review. No sonic model change, fresh IDX-button/audio identity claim, production edit, Git mutation, device action or Waves/reference load occurred.

Exact W008 eight headers are paired with currentmain24b2344's actual387 wrapper. `candidate.patch` changes only the wrapper. UID FQsg, FreqHeads, version505,387 ordered IDs,15 persistent controls,4 programs/names,statev2/8944bytes and reported/neutral-onset0latency are checked by the actual native suite. Hand-authored UI source is untouched; no UI runtime or hardware test is claimed.

The one new lock-free uint64 mailbox packs latest normalized Output float bits plus pending reset and sticky Output-changed flags. After changing Output and clearing Quick Match, the audio caller CAS-publishes the snapshot. The existing joined33ms worker acquire-exchanges it and explicitly supplies that saved value to `audioMasterAutomate`, then supplies exact0 for Quick Match. The SDK's current helper always reads a getter; its public host/effect ABI is used directly and is pinned. SDK code is unmodified. The CAS is lock-free and may retry; no wait-free bound is claimed.

Coalescing was frozen before outputs: the latest click wins for the saved value; an earlier undrained Output change remains sticky through later unchanged clicks. A drained batch emits one reset0 and Output iff that sticky flag is set. There is no per-click notification-count promise. Callback values describe historical click events; concurrent later host parameter writes or state loads need not agree with a subsequent getter. The quiescent final real click must agree with final getters/reset0. Pending events may be discarded at close, and normal host lifetime rules still apply.

Focused normal, ASan+UBSan and TSan results are in RESULT.json. Each completing run covers120 forced20-publication batches,3 unchanged-only batches,7200 actual128frame blocks with concurrent Priority/Output/QuickMatch writes,36 serialized state restores,60 actual joined-worker burst clicks and15 joined close cycles. Every tested callback is compared exactly to its dequeued/published snapshot and reset0; current-getter differences are retained as diagnostics. The white-box concurrent stress stops the original worker and invokes the exact same drain method on an owned background thread so the returned mailbox snapshot is observable. The actual-burst and75-case native tests use the real existing worker. All have zero wrapper host calls/allocations in process and zero callbacks after close; existing SDK GetTime transport queries are separately counted. ASan leak detection is disabled because unsupported in this environment; memory/undefined/thread checking remain active.

Actual native coverage: 75 cases, 225 clicks, 103,608,300 native/core channel samples; max error 0; mismatches 0. Output callbacks: 48, changed clicks: 48; reset callbacks: 225 with exact zero for 225 click windows. All75 stream hashes are required unchanged versus W012. The unchanged48 stationary cases retain96 first/third <=0.1dB checks. Strong limiting and guards retain the W012 protocol and no clipped-sample omission. Audio exists only in scratch memory, with no audio corpus saved.

The original parallel20c/06 bitset/current-getter candidate remains rejected under its original TSan combined gate; exact failed subcondition remains unclassified. Its unchanged original report, patch, stdout/stderr and freezes are pinned in PRIOR-FAILURE-PINS.json. W017 neither erases that failure nor relabels its source. W017 establishes different prospective snapshot-event semantics.

Two W017 setup mistakes are preserved: an outer1000ms timeout interrupted the first compile; then the owned focused host returned1 for unsupported GetTime, causing a diagnosed SDK null-page dereference. Original source/logs and additive correction freezes remain. The candidate source never changed after PLAN-FREEZE. The corrected fixture returns0 and distinguishes existing transport queries from wrapper notifications; no snapshot/reset/coalescing predicate was weakened.

- focused_normal: PASS
- focused_asan_ubsan: PASS
- focused_tsan: PASS
- native_arm32_arm64_build: PASS
- exact_75_cases_225_clicks: PASS
- metadata: PASS
- native_core_audio_bitexact: PASS
- clicked_output_core_parity: PASS
- only_output_changes_and_button_clears: PASS
- state_and_reset: PASS
- latency_zero: PASS
- all_stationary_first_third_within_0p1_db: PASS
- fixed_variable_inplace_parity: PASS
- requested_mix0_bypass_silence_guards: PASS
- output_host_notifications: PASS
- quick_match_reset_exact_zero_notifications: PASS
- all75_hashes_unchanged_vs_W012: PASS

No new all224/248 replay, fresh IDX-button acceptance, listening, MPC CPU/roundtrip or device/UI acceptance was performed. Root owns integration, promotion and fresh acceptance. Native/ARM32/ARM64 build results only establish compilation/SDK validation; source-only builds use --no-ui.
