# MPC DSP target display correction

> Historical checkpoint: this report describes the normalized-threshold diagnostic view introduced before the current Priority-line correction. The current UI uses the [reference-matched Priority/Tilt profile](MPC-IDX-PRIORITY-LINE.md). The normalization measurements below still describe internal DSP behavior.

Changing a Priority shelf previously shifted the plotted line to force it through the gain-control bullseye. That display-only offset could give the opposite sign from the engine's relative threshold targets. The line now uses the engine's actual normalized Priority/Tilt weighting path, all 16 band selections and the real detector-band centers. Audio processing is unchanged.

The left axis shows relative threshold targets from -48 to +48 dB. The right axis shows requested Priority gain from -18 to +18 dB; the bullseye edits that value independently. Shared normalization genuinely changes other bands, including the opposite shelf range. Negative plotted values lower a band's threshold and positive values raise it relative to flat Priority. Values between detector bands are interpolated in log frequency. These are static targets, not live gain reduction, smoothed current weights or an EQ transfer curve.

A separate single-reader publication carries coherent held controls from the serialized control writer to the meter worker. The worker releases its snapshot before calculations and host callbacks. Existing audio history readers and audio prepare/reset/process code remain unchanged. Native parameter IDs/ranges, artwork, manufacturer, UID and ordinary state layout remain unchanged. Existing hidden curve parameters encode the wider display range without adding IDs.

## Direction and defaults

Saved public reference metadata and actual editor captures establish the following physical defaults. FOCUS's desktop declarations, native declarations/Full Reset and core agree. This is a fresh-instance comparison; a vendor factory-preset reset was not invoked.

| Shared audio control | Default |
|---|---|
| Bypass | Off |
| Threshold | 0 dB |
| Auto Gain | Auto |
| Output | 0 dB |
| Speed | 10 ms |
| Knee | Soft |
| Priority gain | 0 dB |
| Tilt | 0 dB |
| Mix | 100% |
| Priority frequency | 1000 Hz |
| Priority type | Bell |
| Priority enabled | On |

Actual reference captures show 1 ms lower-left, 10 ms upper-left and 44 ms upper-right. Public metadata maps the maximum normalized value to 400 ms. Clockwise movement therefore increases milliseconds and slows the response; the proposed inversion is excluded. An exact 400 ms editor screenshot was not captured. Host normalization curves differ between formats; equal physical defaults do not imply equal normalized values.

FOCUS-only Input trim defaults to unity. Quick Match is a momentary action, not a persistent default. Spectra remains Off by default on MPC; a saved reference editor shows live bars, but no comparable public Spectrum Mode default was established. No display-default parity claim is made for that control.

## Verification

- Release desktop/native builds, ARM32/ARM64 SDK builds and all 16 configured CTests pass.
- The helper matches 102,816 engine band values exactly across 6,426 cases. 1,182,384 decoded plot checks have maximum error about 1.27e-6 dB.
- A 676,875-case range survey observed -31.5545 to +17.7589 dB without clipping at the +/-48 dB limits. This is sampled coverage, not a full-domain proof.
- An independent probe matches 65,536 engine band values across four sample rates.
- Publication tests pass normally, under ASan/UBSan and under TSan, including 100 worker lifecycle iterations and parked-writer callback pin-release checks. Their dedicated worker isolates curve publication; it does not qualify every meter-worker interaction.
- Four geometry tests and eight existing skin tests pass. Actual native parameter values render the default and a -12 dB low shelf at 1 kHz with separate axes and bullseye.
- 96 actual-native/core comparisons remain bit-exact at 44.1/48/96 kHz with fixed/irregular blocks, in-place processing, reset and state events. The monitor-aware host passes 19 checks, including all 15 persistent controls. UID FQsg, FreqHeads, 387 ordered IDs, four programs, state v2/ordinary 8944 bytes and zero measured/reported fixed latency are preserved.
- Rebuilt experimental desktop I100 replays all 14 original cached complete streams exactly against their saved reference hashes, including original callbacks and onset/peak positions. No reference plugin was loaded. This preserves prior finite evidence; it adds no general lifecycle, native feedback-port, listening or audible-identity qualification.

An initial live-writer test incorrectly treated any failed bounded pin acquisition as a leaked pin. The corrected test permits acquisition conflicts and checks release strictly with the writer parked. The original failure is retained in the private audit. A missing new-file metadata line in the UI patch was corrected without changing source hunks.

This source remains version 0.5.5 and unreleased. The corrected graph has not been installed or verified on MPC hardware. Release 1.0 and catalog submission remain on hold.
