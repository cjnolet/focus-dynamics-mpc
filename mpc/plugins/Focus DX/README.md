# Focus DX 1.1.0

**Unreleased source version.** The current public download is still **FOCUS Dynamics 1.0.0**, using its original name and installation folder.

**Focus DX** by **FreqHeads** is a spectral dynamics processor designed to bring punch, clarity, and definition to tracks and mixes. It uses frequency-dependent compression to control excessive energy and reveal detail, with adjustable frequency weighting to guide where the processing works hardest. Use it for subtle tonal balancing, firmer dynamic control, or a more upfront, energetic sound.

## Quick start

Choose Full Reset and play a representative section. Turn the touchscreen Threshold dial clockwise for more compression, then adjust Speed and Knee. Guide the frequency balance with Priority and Tilt, press Match to adjust Output for a comparison, and use Mix to choose the amount of processing.

All controls fit on one touchscreen page. Drag the Threshold/Speed/Mix faces or their number/unit readouts vertically, move the graph bullseye, and drag the gain handles on the Input/Output meters. Tilt uses a horizontal thumbwheel.

| Control | Range or choices | Default |
|---|---|---|
| Threshold | 0 to −48 dB on the touchscreen, clockwise for more compression | 0 dB |
| Speed | 1 to 400 ms; clockwise is slower | 10 ms |
| Knee / Auto Gain | Hard or Soft / Off or On | Soft / On |
| Priority gain / frequency | ±18 dB / 20 Hz to 20 kHz | 0 dB / 1 kHz |
| Priority shape / enable | Bell, Low-Shelf, High-Shelf / Off or On | Bell / On |
| Tilt | ±12 dB | 0 dB |
| Input / Output | −30 to +24 dB | 0 dB |
| Mix / Bypass | 0–100% / Off or On | 100% / Off |
| Spectrum | Off, Live, Freeze | Off |

Auto Gain helps compensate for level changes as Threshold moves. Match makes a one-time Output adjustment using the audio playing. They are separate controls and can be used together.

The purple line is the Priority/Tilt control profile, not an EQ response or a gain-reduction meter. It clips outside the ±18 dB view. Shelves and Tilt need not pass through the bullseye. The processing retains a 55 Hz minimum corner frequency, even when the requested frequency is lower.

Positive Tilt asks for more low-frequency compression. Turning Priority Off disables its shaped band while leaving Tilt and Spectrum active. Q-Links retain their original assignments and Threshold direction; use the numeric dB value when comparing them with the touchscreen dial.

## Installation and help

The published 1.0.0 download requires MPC OS 3.10.1 or later with Enable Enhancements and External Plugin Support enabled. Follow the [installation guide](https://github.com/cjnolet/focus-dynamics-mpc/blob/main/docs/INSTALL.md) for its complete folder-copy instructions and original FOCUS Dynamics folder name. Save your project before restarting the MPC app.

Before testing a 1.1.0 source build, read that guide's source-build notes. Back up the old plugin folder outside `VST2 Plugins` and keep only one old/new folder installed. Saved-project discovery across the rename has not been verified on hardware.

[User guide](https://github.com/cjnolet/focus-dynamics-mpc/blob/main/docs/USER_GUIDE.md) · [Build from source](https://github.com/cjnolet/focus-dynamics-mpc/blob/main/docs/BUILD.md) · [Current 1.0.0 download](https://github.com/cjnolet/focus-dynamics-mpc/releases/tag/v1.0.0)

FOCUS Dynamics 1.0.0 was verified on MPC XL, OS 3.11.0.12. Focus DX 1.1.0 has not yet been verified on hardware. Source is MIT licensed, and license notices accompany the plugin.
