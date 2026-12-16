# FreqHeads FOCUS Dynamics 0.3.0

Experimental stereo spectral dynamics for MPC standalone. The same original DSP core also builds as a desktop VST3. Its audio controls use the names, units and defaults of Waves IDX. This is an early reference-tuned model, not a sonically identical replacement. No Waves binaries, source or factory presets are included. No project source license has been selected; the external MPC SDK is MIT licensed.

## Install on MPC standalone

Requires MPC OS **3.10.1 or later**. Enable **Enable Enhancements** and **External Plugin Support** under Preferences > Enhancements (Beta). Unzip the archive and copy the entire **FreqHeads - VST - FOCUS Dynamics** folder into **VST2 Plugins** at the root of a drive. Both ARM32 and ARM64 binaries are included. Load it as an external insert effect, then test audio, controls, project save/reload and CPU in a disposable project. Hardware validation has not yet been performed.

## Controls

MAIN: Threshold (-48..0 dB), Speed (1..400 ms), Output (-30..+24 dB), Mix (0..100%), Knee (Hard/Soft), Auto Gain (Manual/Auto), Bypass and Quick Match.

PRIORITY: Priority Freq (20..20000 Hz), Priority (-18..+18 dB), Tilt (-12..+12 dB), Priority Type (Bell/Lo-Shelf/Hi-Shelf) and Priority On/Off. Controls use native knobs, faders and switches with row-based Q-Link groups. Quick Match is a momentary action that adjusts Output from recent input/output power. Its visual refresh on hardware remains to be checked.

All twelve audio controls are saved by the host. Output is parameter zero to tolerate the MPC's load-time nudge; parameter IDs and ordering must remain stable. Four original starting programs are included: Full Reset, Gentle Control, Bus Focus and Fast Hard. These are not Waves presets. Threshold zero performs no dynamic attenuation. Start with low processing and compare at matched loudness.

## MPC Sample

This effect also has the SDK's Knob FX mapping for MPC Sample firmware **1.4.0+**: knobs are Threshold, Speed, Tilt; SHIFT knobs are Output, Mix, Auto Gain. Other controls remain at the reset preset. Install through its microSD card in SD Card Access mode, with MIDI Config > Dev Enhancements (Beta) > Custom Plug-In Support enabled. Sample hardware behavior has not been tested.

## Validation and limitations

ARM32/ARM64 builds and package validation pass. The native host simulator passes 20 checks with no warnings, including variable blocks, parameter sweeps, state restore, in-place processing and silence. Desktop timing is approximately 0.84% of one core at 128 frames/44.1 kHz; this is not an MPC CPU measurement. The spectral core computes its nonlinear coefficients per analysis frame and uses a packed stereo FFT. Processing and reset allocate no memory.

The spectral bank still differs from IDX in gain, harmonics, priority curves and transients. The fitted lookahead limiter is much closer, but not identical. No visual spectrum graph, Waves factory Bank presets, Live component emulation or device installation is included in this preview. The 0.3.0 DSP/latency has not been tested on MPC hardware; recorded-music listening is also unvalidated.

Version 0.2.4 refines Priority shelves with a measured resonant magnitude profile. Mean relative waveform error is 6.5% lower than 0.2.3 and 63.8% lower than 0.2.2 with matched silent initialization. Individual regressions remain; 206/248 original strict comparisons still fail. Bell processing, all public control IDs/ranges/defaults and latency are preserved. Latency is 1343 samples at 44.1/48 kHz and 2687 at 96 kHz, including dry Mix and bypass. Passing host tests does not establish sonic equivalence.

Version 0.3.0 corrects wet-only Output/Auto Gain routing, measured 20 ms gain/Mix smoothing, native target timing and Hard-knee automatic makeup. Nine fresh low-level combined-control Hard gain-stage cases pass the strict waveform gate, and both procedural mixture sets improve without individual regressions. The original static gate remains 42 passes and 206 failures. Strong limiting, spectral response and transients still differ. All controls, UID FQsg, parameter order and latency are preserved. No automatic hardware installation is included. This DSP preview is separate from the UI-only 0.2.7 build that retained older DSP.
