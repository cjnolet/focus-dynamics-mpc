# Unreleased MPC control corrections

> Historical control-display checkpoint: the current Priority-line behavior is described in [MPC-IDX-PRIORITY-LINE.md](MPC-IDX-PRIORITY-LINE.md). Threshold touch-direction checks below remain applicable.

The touchscreen Threshold dial now reads **0.0 dB at its left end and -48.0 dB
at its right end**. Increasing its touch position means more compression.
The physical dB parameter, saved settings and automation stay intact. This uses
the SDK-supported inverse handle for the pointer and full-face drag; the number
continues to show the real threshold. Q-Links, Knob FX, numeric popups and focused
data-wheel orientation still follow the host's original parameter direction.
The new touch behavior needs a fresh MPC check.

The Priority graph previously drew an obsolete fitted curve. It now uses the
current analog weighting shape as an anchor-relative **Priority control**
profile, keeping the line beneath the visible bullseye while frequency and gain
move. A common reference preserves relative frequency weights before the
+/-18 dB display clip. This editing profile is not a normalized compression
threshold, EQ transfer response or live gain-reduction meter. The editing
frequency follows the handle down to 20 Hz; the audio kernel's separate 55 Hz
corner floor remains unchanged. No audio equation or core normalization was
changed for these UI corrections.

Independent review rejected the first new pixel model: 90 half-pixel positions
selected the wrong strip, with up to 0.866259 dB/four pixels of visible error.
The additive correction matches actual JUCE float operation order and
nearest-even bullseye placement. Its author audit covers 107,363 X positions
and 82,935 anchor cases; an independent audit checks 102,760 positions and all
4,050 original problem cases. Both report zero mismatches; actual artwork is
within one opaque pixel of the target. The old failed results are preserved.

The final combined source passes 15 configured CTests, native/ARM32/ARM64
builds and 19 persistent-control host checks. The actual native library matches
the core bit for bit across 96 automation comparisons, including irregular
blocks, in-place processing and resets. The audit first reported 84/96 because
its legacy caller fed current requested edits into the bare DSP while the
native adapter holds its last active delivery throughout Bypass. Untouched
H087 produced the identical failure report, and both native builds produce
identical complete audio hashes in all twelve flagged cases. The globally
corrected caller holds Parameters and the explicit 64-bit output target;
original cases, events and error gates are unchanged. This is native/core
wiring evidence, not new IDX matching. [Both reports and A/B hashes](measurements/2026-12-19-native-delivery-audit.json)
remain public. The unrelated raw SDK host diagnostic also retains four live
meter-value restore failures; all fifteen persistent controls pass the named
monitor-aware checker. Original setup/cache failures remain in the local audit.

See the [sanitized UI measurements](measurements/2026-12-19-mpc-control-fixes.json)
and [buildable sample-exact desktop experiment](I100-BUILDABLE-INTEGRATION.md).
UID FQsg, 387 parameter IDs, four programs, ordinary state v2/8944 bytes and
reported latency 0 are retained. The source remains 0.5.5/unreleased. A local
preview ZIP is prepared, but these corrections have not been installed on MPC.
The user has explicitly paused 1.0 release and catalog publication.
