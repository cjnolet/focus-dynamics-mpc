# Usage and installation

Read the checkout's `docs/INSTALL.md`, `docs/USER_GUIDE.md` and `CHANGELOG.md`.
Canonical online guides are under
https://github.com/freqheads/focus-dx-mpc/tree/main/docs .

## Version and installation

At this release checkpoint, **Focus DX 1.2.0** supersedes the older
**Focus Dynamics 1.0.0** download. Verify current metadata
before acting; do not confuse a main-branch screenshot or local ZIP with a release.

The combined ZIP is `FOCUS-Dynamics-1.2.0-mpc-sdk.zip`; the legacy filename is
retained for catalog compatibility. Its folder is `FreqHeads - VST - Focus DX`.
The older 1.0.0 folder was `FreqHeads - VST - FOCUS Dynamics`.
The 1.2.0 MPC download selects the optimized CPU profile; source builds keep
their standard default unless `--approximate-cpu` is supplied.
Preserve published filenames. Install the complete
folder under `<drive>/VST2 Plugins/`, with MPC OS 3.10.1+ and both enhancement /
external-plugin switches enabled. Keep only one of the old/new plugin folders
inside `VST2 Plugins` while testing; keep backups outside that scan directory.

An app restart loads the changed plugin and skin. Before restarting, establish
that the current project is saved and the restart is authorized; use applicable
existing session approval. A build-only or documentation task is not an install.
Use project copies to test discovery across the renamed folder, recall and rollback.
The exact 1.0.0 build was verified on MPC XL / OS 3.11.0.12. The owner accepted
the later optimized preview and native UI corrections on that device, but an
exact 1.2.0 release hardware test is not recorded. Existing software comparisons
use a Mac-hosted native library, not a measured MPC CPU test.
MPC Sample and Gen1 require their own verification.

## Practical control behavior

Start at Full Reset, play representative audio, adjust compression, then press
Match and use Bypass to compare.

- Touchscreen Threshold moves from 0 to −48 dB clockwise: more compression.
  Retained Q-Link/Knob FX direction moves toward 0 dB as its value increases.
- Speed defaults to 10 ms; clockwise increases time toward 400 ms and is slower.
- Auto Gain supplies threshold-related makeup. Match / Quick Match makes a
  one-time Output adjustment using the current signal. Let audio settle; neither
  function guarantees equal future loudness for every signal.
- Priority changes relative frequency-dependent compression. The purple line is
  a control profile, not an output EQ or gain-reduction reading. Its viewport is
  ±18 dB; the bullseye is a separate control handle. The effective minimum corner
  is 55 Hz even when requested Frequency is lower.
- Priority Off retains settings; independent Tilt and Spectrum still operate.
  Positive Tilt favors more low-frequency compression.
- Peak protection can act at Mix 0% and during Bypass on very hot input.
- Spectrum Off/Live/Freeze affects the display independently of audio processing.

Use the guide's tables for the complete defaults, gestures, presets and Q-Links.
For sound/graph complaints, distinguish requested controls, delivered DSP state,
monitor data and drawing before modifying the audio engine.
