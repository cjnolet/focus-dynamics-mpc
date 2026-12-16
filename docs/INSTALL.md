# Installation

## MPC standalone preview

The native package is built at:
```
mpc/plugins/FOCUS Dynamics/dist/focus-dynamics-0.4.2-mpc.zip
```

It contains `FreqHeads - VST - FOCUS Dynamics/`, with ARM32 and ARM64 binaries, `plugin.json`, `version.xml`, native touchscreen skins, and installation instructions. The desktop VST3 is a separate build and does not run on the MPC.

MPC standalone requires **MPC OS 3.10.1 or later**, with **Enable Enhancements** and **External Plugin Support** enabled under Preferences > Enhancements (Beta). Unzip the archive and copy the entire `FreqHeads - VST - FOCUS Dynamics` folder into `VST2 Plugins` at the root of a drive. Rescan/restart as appropriate for the host, load the external effect, and verify audio, every control, Q-Links, save/reload and CPU in a disposable project. Both binaries pass offline validation; the 0.4.2 DSP/latency has not been tested on MPC hardware.

For **MPC Sample**, this effect supports the SDK's Knob FX format on firmware **1.4.0+**. Enable MIDI Config > Dev Enhancements (Beta) > Custom Plug-In Support and install via microSD in SD Card Access mode. Knobs: Threshold, Speed, Tilt. SHIFT knobs: Output, Mix, Auto Gain. The other settings use the reset preset. See the SDK's `docs/knob-fx.md` for the device-specific SD procedure.

A network test install uses the SDK's official `mpc_remote.py` workflow and needs the target IP and explicit user authorization. No device files have been modified by this DSP tuning work. Separate UI-only versions through 0.2.7 used older DSP; this preview does not replace them automatically.

## Desktop VST3

With the optional JUCE build enabled, macOS output is:
```
build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3
```

This stereo effect has all twelve audio controls, a Quick Match button and host state saving. Copy the bundle to your user VST3 directory if desired and rescan your DAW. It has been hosted with Pedalboard and compared against the compiled renderer, but the editor still needs interactive visual review. See [BUILD.md](BUILD.md).
