# Install FOCUS Dynamics 1.0.0

Download `focus-dynamics-1.0.0-mpc.zip` from the [1.0.0 release](https://github.com/cjnolet/focus-dynamics-mpc/releases/tag/v1.0.0). It contains both ARM builds, the touchscreen skin, license notices and installation instructions.

1. Unzip it and copy `FreqHeads - VST - FOCUS Dynamics` into `VST2 Plugins` at the root of your chosen USB drive, SD card or internal drive. Keep the folder name intact. Back up an existing copy before replacing it.
2. Use MPC OS **3.10.1 or later** and enable **Preferences → Enhancements (Beta) → Enable Enhancements and External Plugin Support**.
3. Save your project and restart the MPC app so it rescans the plugin and skin. Unsaved edits are lost during a restart.
4. Load FOCUS under **External Plugins** as an insert effect. After an update, remove and re-add an existing instance if its skin does not refresh. Test audio, controls and project save/reload before a performance.

The release also provides `FOCUS-Dynamics-1.0.0-mpc-armv7.zip` and `FOCUS-Dynamics-1.0.0-mpc-aarch64.zip` for OpenMPC catalog tooling. The combined SDK ZIP above is the direct folder-copy package; do not mix individual files from different packages or preview versions.

## MPC Sample

This effect supports Knob FX on firmware **1.4.0 or later**. Enable **MIDI Config → Dev Enhancements (Beta) → Custom Plug-In Support**, and install through the microSD card in **SD Card Access** mode. The three knobs control Threshold, Speed and Tilt; SHIFT accesses Output, Mix and Auto Gain. MPC Sample does not use the touchscreen skin. This mapping is built but has not been verified on MPC Sample hardware.

## Compatibility

The release preserves native UID `FQsg`, FreqHeads branding, all 387 parameter IDs/order, four programs and state version 2. Ordinary/default state chunks remain 8,944 bytes; optional control-history extensions can be longer. Very old implementations can reject those extensions. The causal DSP has zero reported/measured fixed plugin latency in local native checks; device roundtrip latency is separate.

The desktop VST3 remains an optional experimental source build, documented in [BUILD.md](BUILD.md). It is not needed for standalone MPC.
