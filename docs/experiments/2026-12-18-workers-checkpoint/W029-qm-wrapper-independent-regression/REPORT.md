# W029: independent W024 review and deterministic SDK regression

**INDEPENDENT_WRAPPER_ONLY_ACCEPTANCE_RECOMMENDED**. Exact W024 is eligible for
root's wrapper-only promotion. This independently closes its controlled
ownership-test gap with real audio-process publications. It does not accept a
new Quick Match DSP algorithm, vendor-button match, audible identity, arbitrary
concurrent mirroring transaction, or device behavior.

The isolated source-only archive is current-main 24b2344 plus the exact sealed
W024 wrapper, one friend test-access declaration, an optional CMake target, and
the new deterministic test. All eight E056 DSP headers are byte-identical to
current main; W008 is excluded. The public doc was added after test completion
and contains no runtime code. Original/shared source, Git/index, SDK, references,
and device were not edited. No audio files or dense arrays were created.

Before outputs, PLAN-FREEZE.json and SOURCE-FREEZE.json fixed the independent
fixtures/equations/gates and exact source/test/SDK pins. The 32 cases use 44.1 and
96 kHz, passive and real-setter mirroring owned hosts, fixed procedural stereo
signals, half-second warmup, and raw 128-frame blocks. The test stops and joins
the wrapper worker while host/effect pointers are null, then uses the actual
SDK createEffect glue. Its friend helper only stops/joins and drains. No pending
mask is read or injected, and there are no test sleeps or timing success rules.

All 32 cases pass normally and under ASan+UBSan (empty sanitizer stderr):

- Real Quick Match Output change A, then later host Output B or saved-state B:
  drain emits B and mirroring retains B.
- Real consumed click with pending reset, then a new pinned click: old drain
  skips reset and retains 1; next real process consumes it, next drain resets 0.
- Two actual changed clicks followed by an actual unchanged bypass click:
  sticky coalescing emits one latest Output and one reset; next drain is empty.
- Mix zero, Bypass, silence, and neutral unchanged Output: no Output callback,
  exactly one reset 0, and finite scratch audio.

Eight applicable CTests pass, including the new target, existing core contracts,
observed controls, MPC/one-page adapters, Knee, stability, and audio lifecycle.
The source archive has no index, so its hygiene CTest was deliberately excluded
and the exact unchanged hygiene script passed against read-only tracked main.
Seven unchanged one-page UI tests pass. Their initial invocation failed before
test execution because the research venv lacked PIL. The retained additive
UI-SETUP-CORRECTION-FREEZE.json reused an existing read-only Pillow dependency
with matching Python ABI; no install/source/fixture/numerical change occurred.
Only the failed setup step was retried. Normal and sanitizer suite outputs were
not rerun or overwritten. ASan leak detection was disabled as unsupported here;
address and undefined checks remained enabled.

The independent reducer imports none of W024's analysis code. It verifies 94
W024 final pins, 20 source pins, three SDK pins, seven plan pins and six earlier
rejection pins. It independently reproduces 75 native cases / 225 clicks /
103,608,300 compared channel samples, zero native/core error/mismatches, all 75
full audio hashes and all 225 clicked Output values exactly equal current E056
native baseline. It reproduces 144 changed clicks with 144 Output callbacks,
225 explicit zero resets, 45 unchanged guard clicks, and 24 fixed versus
irregular/in-place pairs. The baseline sends zero Output/button callbacks.
Three-rate metadata confirms all 387 ordered IDs, 15 persistent controls, four
programs/names, state v2/8944, FQsg/FreqHeads/version505 and API/neutral onset 0.
The new deterministic test separately checks all 387 ordered IDs and state
format/size, identity, programs and API latency on its ownership cases.

The reducer also verifies sealed W024 normal/ASan+UBSan/TSan evidence. Each
reports 16 controlled ownership sequences, eight new-click sequences, 120
coalescing batches, 7200 concurrent audio blocks, 36 serialized restores, 60
actual-worker burst clicks, 15 joined close cycles, zero audio-thread wrapper
hostcalls/allocations and zero callbacks after close. Original later-getter
divergences remain: normal 871, ASan 132, TSan 6024. All finite normalized values
and exact divergence counts independently check. Native/ARM32/ARM64 SDK build
logs and pinned binaries verify zero errors/warnings and lock-free uint32
assertions. These larger runs were independently reduced, **not rerun**.

Source audit: release fetch_or follows actual Output/button stores; acquire
exchange consumes the sticky pending flags. The unchanged SDK helper reads the
current normalized Output in the host-call argument, eliminating historical
float payload replay. A reset's eligibility is the current QuickMatch==0 read;
an already-installed newer 1 blocks the old literal-zero reset. Neither read
is a transaction with subsequent setters/host callbacks. An arbitrarily later
write can therefore differ, and an arbitrary concurrent mirroring policy is
not certified. Existing destructor release-stop/join precedes base destruction;
SDK effClose deletes the plugin before freeing AEffect under ordinary
nonreentrant host lifetime. Pending events may be dropped at close. The
deterministic fixture joins before assigning SDK host/effect pointers, avoiding
an unsynchronized setup assumption in that test. No new synchronization of the
production SDK factory or reentrant-close contract is claimed.

Existing stationary level diagnostics remain 60/96 within 0.1 dB and maximum
absolute error 0.7180657410962089 dB, exactly baseline. They do not become passes
because notifications work. No new reference loads, all224 rerender, listening,
MPC UI/CPU/roundtrip, hardware install, or full sonic-identity test occurred.

Reviewable deliverables:

- public-regression.patch: additive to exact W024; only one friend declaration,
  tests/quickmatch_notifications.cpp, optional CMake target and sanitized doc.
- candidate.patch: full current-main-to-W024-plus-regression/doc change.
- PUBLIC-VALIDATION.md: sanitized documentation with exact generic SDK and
  sanitizer commands. The SDK, private reports, binaries and audio stay out of Git.
- INDEPENDENT-EVIDENCE-REVIEW.json: independent scalar reduction and source audit.
- PATCH-APPLICATION-CHECK.json: both patches pass git apply --check against owned
  main/W024 check fixtures without modifying the index or applying to production.

Root owns final source acceptance, publication and any later device approval.
