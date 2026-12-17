# Install the local preview

FOCUS 0.5.2 is an experimental zero-added-latency build targeting IDX LIVE behavior. Local tests pass; no MPC hardware installation or roundtrip/CPU validation has occurred.

For standalone MPC, use `mpc/plugins/FOCUS Dynamics/dist/focus-dynamics-0.5.2-mpc.zip`. It contains ARM32/ARM64 and the existing touchscreen/Q-Link mappings. MPC OS **3.10.1 or later** is required. Enable **Preferences → Enhancements (Beta) → Enable Enhancements and External Plugin Support**, and copy `FreqHeads - VST - FOCUS Dynamics` into `VST2 Plugins` on the chosen drive. Keep the folder name intact. When testing on hardware, save/reload a project and verify every control and CPU load.

This effect also supports **MPC Sample Knob FX**, firmware **1.4.0 or later**. Enable **MIDI Config → Dev Enhancements (Beta) → Custom Plug-In Support**, and install through its microSD card in **SD Card Access** mode. Only the three normal knobs and their three SHIFT mappings are available there.

The optional macOS package is `dist/focus-dynamics-0.5.2-macos-vst3.zip`. Its signed `FOCUS Dynamics.vst3` can be copied to the user's VST3 directory when a desktop installation is desired. Local verification loads the build directly and does not require installation.

The Knee-transition correction passed ten new reference streams with a small targeted improvement; full sonic identity remains incomplete. Both builds preserve parameter IDs and saved values. The new causal DSP and zero latency intentionally differ from older FOCUS renders. Bypass/Mix 0 retain Live's final ±0.99 guard. Remaining transient/Priority/Tilt/Quick Match limitations are in the [current report](LIVE-KNEE-TUNING-0.5.2.md).
