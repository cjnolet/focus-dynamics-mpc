# Quick Match host notifications

Quick Match changes Output and clears its momentary button during audio
processing. The MPC wrapper now queues notification flags for its existing UI
worker. When the worker drains them, it reports the Output value read by the
SDK at that point. A later host Output write or saved-state restore therefore
supplies the notification value instead of an earlier click's stored value.
The worker sends an explicit button reset of zero only when the current button
is zero; a newer unconsumed click remains set for the next audio block.
Repeated events coalesce, so a callback for each individual click is not
promised. Closing the plugin joins the existing worker before destruction.

This changes wrapper notifications only. All eight DSP headers, the Output
mapping, 387 ordered parameter IDs, 15 persistent controls, four programs,
FreqHeads/FQsg identity, version 505, state version 2 / 8944 bytes, and reported
zero latency are preserved. There is no added audio queue or delay.

## Reproduce the deterministic regression

Use a separately obtained MPC Plugin Builder SDK checkout containing
`framework/mpc_plugin.h`. The SDK is not distributed in this repository.
The optional target includes the actual wrapper and SDK; no replacement
parameter framework or stored pending-event fixtures are used.

```sh
cmake -S . -B build-qm -DFOCUS_MPC_SDK_DIR=/path/to/mpc-plugin-builder-sdk
cmake --build build-qm --target focus_quickmatch_notifications_test -j2
ctest --test-dir build-qm -R '^focus_quickmatch_notifications_test$' --output-on-failure
```

The test first stops and joins the wrapper's existing worker while its host and
effect pointers are still null, then creates its owned effect with the real
SDK glue. A single friend declaration permits only stopping/joining that worker
and invoking its notification drain. All pending notifications come from real
audio processing. The test neither reads nor writes pending bits, sleeps, nor
uses timing-based success conditions. Audio is generated into small scratch
buffers and no audio files are created.

The 32 cases cover 44.1 and 96 kHz with passive and mirroring hosts. The latter
reflects notifications through the SDK's real parameter setter. Checks cover:

- A real changed click followed by a later host Output write or state restore:
  callback and final Output equal the later value.
- A consumed click followed by a new button click before draining: the old
  reset leaves the new click set; subsequent processing consumes it and sends
  zero.
- Two changed clicks and an unchanged click before draining: one current
  Output callback and one reset survive, then an empty drain stays empty.
- Mix zero, Bypass, silence, and neutral unchanged Output: one reset and no
  Output callback.

ASan and UBSan can run the same deterministic target with Clang:

```sh
cmake -S . -B build-qm-sanitized -DFOCUS_MPC_SDK_DIR=/path/to/mpc-plugin-builder-sdk \
  -DCMAKE_CXX_COMPILER=clang++ \
  -DCMAKE_CXX_FLAGS='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer'
cmake --build build-qm-sanitized --target focus_quickmatch_notifications_test -j2
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 \
  ./build-qm-sanitized/focus_quickmatch_notifications_test
```

Leak detection was disabled on the validation host because it is unsupported
there; address and undefined-behavior checks remained enabled. The macOS host
used its installed Command Line Tools SDK and libc++ headers explicitly. Other
toolchains may need their usual platform configuration.

## Validation scope

All 32 new deterministic cases passed normally and under ASan+UBSan, with empty
sanitizer stderr. Eight applicable CTests passed, including the new target and
existing core, MPC adapter, one-page adapter, stability, and audio-lifecycle
tests. The unchanged main Git index passed the audio-hygiene check separately
because the private test archive has no Git index. Seven existing one-page skin
tests passed. The first UI invocation failed before running tests because its
Python environment lacked Pillow; the unchanged tests passed using an already
installed read-only Pillow dependency. That setup failure is retained in the
private audit.

Independent review also verified and reduced the sealed exact-wrapper evidence;
these larger runs were not repeated for this regression-test addition:

- 75 actual native cases / 225 clicks / 103,608,300 channel samples: native/core
  maximum error zero; all full stream hashes and clicked Output values exactly
  match the current DSP native baseline. There were 144 Output callbacks for
  144 changed clicks and 225 explicit zero resets; baseline had no such
  callbacks. Twenty-four fixed versus irregular/in-place pairs match.
- Normal, ASan+UBSan, and TSan focused runs each cover 16 later-value ownership
  sequences, eight pending-new-click sequences, 120 coalescing batches, 7200
  concurrent audio blocks, 36 serialized state restores, 60 actual-worker burst
  clicks, and 15 joined close cycles. Each reports zero audio-thread wrapper
  callbacks, zero audio allocations, and zero callbacks after close. Existing
  SDK transport queries are counted separately.
- Native, ARM32, and ARM64 SDK builds pass with zero validation errors or
  warnings. Their lock-free uint32 assertion and metadata checks pass.

The notification getter and reset guard are individual read points, not a
transaction with later concurrent host writes or callbacks. Larger stress runs
retain all differences from subsequent getters; those are not hidden or
asserted equal. Arbitrary concurrent mirroring policies are not certified.
The deterministic regression covers serialized ownership boundaries, while
the separate sealed tests cover the actual worker and lifecycle.

This is not new DSP or vendor-button matching acceptance. Existing stationary
Quick Match level checks remain 60/96 within 0.1 dB, with maximum error about
0.7181 dB, exactly as baseline. No new reference plugin loads, sonic-identity,
listening, hardware CPU, MPC UI, deployment, or device round-trip validation
was performed for this wrapper fix.
