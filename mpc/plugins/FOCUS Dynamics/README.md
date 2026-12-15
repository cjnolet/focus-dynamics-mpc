# FreqHeads Focus Dynamics 0.2.1

Experimental stereo spectral dynamics for MPC standalone. The same original DSP core also builds as a desktop VST3. Its audio controls use the names, units and defaults of Waves IDX. This is an early reference-tuned model, not a sonically identical replacement. No Waves binaries, source or factory presets are included. No project source license has been selected; the external MPC SDK is MIT licensed.

## Install on MPC standalone

Requires MPC OS **3.10.1 or later**. Enable **Enable Enhancements** and **External Plugin Support** under Preferences > Enhancements (Beta). Unzip the archive and copy the entire **FreqHeads - VST - Focus Dynamics** folder into **VST2 Plugins** at the root of a drive. Both ARM32 and ARM64 binaries are included. Load it as an external insert effect, then test audio, controls, project save/reload and CPU in a disposable project. Hardware validation has not yet been performed.

## Controls

MAIN: Threshold (-48..0 dB), Speed (1..400 ms), Output (-30..+24 dB), Mix (0..100%), Knee (Hard/Soft), Auto Gain (Manual/Auto), Bypass and Quick Match. The Output Stage includes stereo peak meters (-60 to +6 dBFS) with a 24 dB/second fall.

PRIORITY: drag the graph to set Priority Freq (20..20000 Hz) and Priority (-18..+18 dB). These have readouts but no duplicate knobs or Q-Link assignments. Tilt (-12..+12 dB), Priority Type (Bell/Lo-Shelf/Hi-Shelf) and Priority On/Off remain separate controls. Controls use native knobs, faders and switches with row-based Q-Link groups. Quick Match is a momentary action that adjusts Output from recent input/output power. Its visual refresh on hardware remains to be checked.

All twelve audio controls are saved by the host. Two additional non-automatable output monitor parameters publish live meter values and do not affect audio. Output is parameter zero to tolerate the MPC's load-time nudge; parameter IDs and ordering must remain stable. Four original starting programs are included: Full Reset, Gentle Control, Bus Focus and Fast Hard. These are not Waves presets. Threshold zero performs no dynamic attenuation. Start with low processing and compare at matched loudness.

## MPC Sample

This effect also has the SDK's Knob FX mapping for MPC Sample firmware **1.4.0+**: knobs are Threshold, Speed, Tilt; SHIFT knobs are Output, Mix, Auto Gain. Other controls remain at the reset preset. Install through its microSD card in SD Card Access mode, with MIDI Config > Dev Enhancements (Beta) > Custom Plug-In Support enabled. Sample hardware behavior has not been tested.

## Validation and limitations

ARM32/ARM64 builds and package validation pass. The meter-aware native host simulator passes 19 checks with no warnings, including variable blocks, parameter sweeps, state restore, in-place processing and silence. Desktop timing is approximately 0.5% of one core at 128 frames/44.1 kHz; this is not an MPC CPU measurement. The shared core uses lookup tables to avoid per-sample transcendental math.

The causal filter bank still differs from IDX in phase, harmonics, soft knee, priority curves and transients. The hard output ceiling is not a reproduction of IDX's limiter. No visual spectrum graph, Waves factory Bank presets, Live component emulation or device installation is included in this preview. Standalone MPC hardware and music listening tests are the next step.
