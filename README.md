# FOCUS Dynamics MPC

FreqHeads FOCUS Dynamics is an experimental adaptive spectral dynamics effect intended for standalone MPC. Development uses an installed, licensed Waves IDX VST3 as a reference. FOCUS has an original DSP implementation and is not affiliated with Waves or Akai.

## Documentation
- [Controls and current capabilities](docs/USER_GUIDE.md)
- [Build and test](docs/BUILD.md)
- [Installation and native deployment status](docs/INSTALL.md)
- [IDX comparison and tuning](docs/COMPARISON.md)
- [Initial measurements](docs/measurements/2026-12-15.json)
- [Current gain controls and matching progress](docs/GAIN-CONTROLS-0.3.0.md)
- [Spectral engine baseline](docs/SPECTRAL-ENGINE.md)
- [0.2.1 waveform verification baseline](docs/WAVEFORM-VERIFICATION.md)

## Build and test
```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

CMake builds `focus_test`, `focus_gain_clock_test` and `focus_render`. Optional targets build the desktop VST3 and verify the MPC adapter. The C++17 core uses a streaming 18-band spectral bank, stereo-linked detection, threshold-dependent compression, speed, knee, priority shaping, tilt, auto gain, parallel mix and a lookahead limiter. `process()` does not allocate memory. Call `prepare()` outside the audio thread and pass a parameter snapshot per block.

## Matching controls

The core, native MPC adapter, desktop VST3 and renderer use IDX's audio control names, units, defaults and ranges. The same settings JSON drives both processors; no Amount-to-Threshold or normalized-Tilt mapping is needed. Quick Match is a core action that updates Output. [The captured VST3 inventory](tools/settings/idx-parameters.json) records the installed reference's controls.

## Status

Version 0.3.0 is an offline-validated DSP preview with ARM32/ARM64 MPC packages and an optional macOS VST3. See [installation](docs/INSTALL.md). The native MPC adapter, touchscreen knobs/faders/switches, four original starting presets, host state persistence and a desktop VST3 are implemented. Spectrum graphs, Waves factory Bank presets, generic MIDI controller parameters and physical hardware validation remain pending. DSP control coverage does not establish sonic identity: measurable spectral and transient differences remain. Reported latency is 1343 samples at 44.1/48 kHz and 2687 at 96 kHz; the renderer and VST3 host compensate it. Procedural instrument mixtures have been tested; recorded-music listening and MPC hardware remain unvalidated. No license has been selected yet.

Version 0.2.4 reduces mean relative waveform error by 63.8% versus 0.2.2 with equal silent initialization, including a further 6.5% reduction from 0.2.3 through improved Priority shelves. Bell processing remains bit-identical to 0.2.3. Individual regressions remain documented, and the strict gate still rejects 206 of 248 original comparisons. FOCUS is not sonically identical to IDX. See the linked engine report for current evidence and limitations.

Version 0.3.0 corrects wet-only Output/Auto Gain routing, 20 ms gain/Mix smoothing, native target timing and Hard-knee automatic makeup. Both procedural mixture sets improve without individual regressions; nine fresh low-level Hard gain-stage automation cases pass the strict waveform gate. The original static suite remains at 206/248 failures. See [the gain report](docs/GAIN-CONTROLS-0.3.0.md) for evidence and remaining spectral/limiter differences.
