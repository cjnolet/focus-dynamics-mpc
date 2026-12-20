# FreqHeads FOCUS Dynamics 1.0.0

FOCUS is a stereo spectral dynamics effect for standalone MPC. It adds zero samples of plugin signal latency in native tests. Shape frequency-dependent compression with Priority frequency/gain, Bell/Low-Shelf/High-Shelf modes and independent Tilt.

## Controls

All controls fit on one touchscreen page. Drag the Priority bullseye, Threshold/Speed/Mix faces or readouts, and Input/Output handles on the meters. The four Q-Link groups cover dynamics, mix/makeup, Priority/Match, and gain.

| Control | Range | Default |
|---|---|---|
| Threshold | 0 to −48 dB, clockwise for more compression | 0 dB |
| Speed | 1 to 400 ms; clockwise slows response | 10 ms |
| Knee / Auto Gain | Hard or Soft / Off or On | Soft / On |
| Priority gain / frequency | ±18 dB / 20 Hz to 20 kHz | 0 dB / 1 kHz |
| Priority shape / enable | Bell, Low-Shelf, High-Shelf / Off or On | Bell / On |
| Tilt | ±12 dB | 0 dB |
| Input / Output | −30 to +24 dB | 0 dB |
| Mix / Bypass | 0–100% / Off or On | 100% / Off |
| Spectrum | Off, Live or Freeze | Off |

Quick Match adjusts Output for an A/B comparison. Auto Gain is a separate threshold-dependent makeup control. Four original starting presets are included. Input trim is a FOCUS-only control.

The purple line is the Priority/Tilt profile before detector normalization, not output EQ or measured gain reduction. Shelves and Tilt need not pass through the bullseye. The engine retains its 55 Hz corner floor. Below the first raw sample near 49 Hz the same response continues analytically; this extra interval is inferred rather than directly qualified by reference pixels. Transparent frames, visibility conditions and opaque gutters constrain the line to its ±18 dB viewport. Left dB ticks remain; extra right labels and upper graph captions are removed.

## Installation and recall

Follow INSTALL.txt. Requires MPC OS 3.10.1 or later and Preferences → Enhancements (Beta) → Enable Enhancements and External Plugin Support. Save your project before restarting the MPC app, then load FOCUS under External Plugins.

MPC Sample uses Knob FX on firmware 1.4.0 or later with Custom Plug-In Support enabled, installed through microSD in SD Card Access mode. Knobs are Threshold/Speed/Tilt; SHIFT is Output/Mix/Auto Gain. Its touchscreen skin is not used.

Identity remains FreqHeads/FQsg, 387 ordered parameters, four programs and state v2. Ordinary chunks contain 8944 bytes; optional history extensions can be longer and very old readers can reject them.

## Verification and limits

The final display preview was accepted on MPC XL after all runtime files were read back and the app restarted. Release validation records versioned artifact checks separately. Gen1, MPC Sample hardware, measured MPC CPU and audio-interface roundtrip are not verified. Complete sonic identity with IDX Live for all settings and signals is not certified.

Owned FOCUS source is MIT licensed; see Content/LICENSE.txt and preserve Content/THIRD_PARTY_NOTICES.txt. Source, build instructions and detailed validation: https://github.com/cjnolet/focus-dynamics-mpc
