# FreqHeads FOCUS Dynamics 0.4.0

Experimental stereo spectral dynamics for standalone MPC, with an optional desktop VST3 sharing the original DSP. Its twelve audio controls use IDX's names, units, ranges and defaults. FOCUS is not sonically identical to IDX and is not affiliated with Waves or Akai. No Waves binaries, source, captured impulse tables or factory presets are included. No project source license has been selected; the external MPC SDK is MIT licensed.

## Install

Requires MPC OS 3.10.1 or later. Enable Enable Enhancements and External Plugin Support under Preferences > Enhancements (Beta). Unzip and copy the entire FreqHeads - VST - FOCUS Dynamics folder into VST2 Plugins at the root of a drive. Both ARM32/ARM64 binaries are included. Test audio, controls, Q-Links, project save/reload, delay compensation and CPU in a disposable project. The 0.4 DSP has not been tested on hardware. A VST3 cannot run on standalone MPC.

## Controls

MAIN: Threshold (−48..0 dB, effective 0.1 dB), Speed (1..400 ms), Output (−30..+24 dB), Mix (0..100%), Knee (Hard/Soft), Auto Gain (Manual/Auto), Bypass and Quick Match.

PRIORITY: Priority Freq (20..20000 Hz), Priority (−18..+18 dB), Tilt (−12..+12 dB), Priority Type (Bell/Lo-Shelf/Hi-Shelf), and Priority On/Off. Threshold 0 means no attenuation. Output and automatic makeup affect the wet branch; Mix blends it with dry. Quick Match adjusts Output from recent input/output levels.

All twelve audio controls are saved. Parameter 0 is Output; IDs/order and native UID FQsg are preserved. Four original programs are included: Full Reset, Gentle Control, Bus Focus and Fast Hard. These are not Waves presets.

## MPC Sample

Supports Knob FX format on MPC Sample firmware 1.4.0 or later. Enable MIDI Config > Dev Enhancements (Beta) > Custom Plug-In Support; install through microSD in SD Card Access mode. Knobs: Threshold, Speed, Tilt. SHIFT: Output, Mix, Auto Gain. Other controls use the reset program. Sample hardware behavior is untested.

## Validation and limits

Core, observed-reference regressions and sanitizers pass. ARM32/ARM64 package validation has zero errors/warnings; native simulator 20/20 passes with no warnings. Actual native/core audio is bit-identical across 96 automation cases. The signed VST3 matches the core across static and dynamic checks. Reported latency is 1343 samples at 44.1/48 kHz and 2687 at 96 kHz. Processing/reset allocate no memory. Native simulator average CPU is about 1.76% of one desktop core at 128 frames/44.1 kHz; MPC CPU is not measured.

Version 0.4 replaces WOLA with an original analytic FIR bank and continuously updated rectified dynamics, plus measured Threshold/Knee/Speed staging. Mean relative waveform error is 68.1% below 0.3 across 208 original active comparisons. Both procedural music sets improve every clip; individual original/shelf cases regress. Strict original checks pass 43/248; 205 still fail. Negative Tilt, selected Bell settings, stereo envelopes and limiting remain different. No spectrum graph, Waves factory Bank presets or Live-component emulation is included.

This DSP preview is separate from the UI-only 0.2.7 hardware build, which retained older DSP. No device installation or network restart is included.
