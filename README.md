# FOCUS Dynamics MPC

FreqHeads FOCUS Dynamics is an experimental adaptive spectral dynamics effect intended for standalone MPC. Development uses an installed, licensed Waves IDX VST3 as a reference. FOCUS has an original DSP implementation and is not affiliated with Waves or Akai.

## Documentation
- [Controls and current capabilities](docs/USER_GUIDE.md)
- [Build and test](docs/BUILD.md)
- [Installation and native deployment status](docs/INSTALL.md)
- [IDX comparison and tuning](docs/COMPARISON.md)
- [Initial measurements](docs/measurements/2026-12-15.json)
- [Waveform verification and remaining differences](docs/WAVEFORM-VERIFICATION.md)

## Build and test
```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

Both `focus_test` and `focus_render` are built by CMake. Optional targets build the desktop VST3 and verify the MPC adapter. The C++17 core uses a complementary causal filter bank, stereo-linked envelopes, threshold-dependent compression, speed, knee, priority shaping, tilt, auto gain, output and parallel mix. `process()` does not allocate memory. Call `prepare()` outside the audio thread and pass a parameter snapshot per block.

## Matching controls

The core, native MPC adapter, desktop VST3 and renderer use IDX's audio control names, units, defaults and ranges. The same settings JSON drives both processors; no Amount-to-Threshold or normalized-Tilt mapping is needed. Quick Match is a core action that updates Output. [The captured VST3 inventory](tools/settings/idx-parameters.json) records the installed reference's controls.

## Status

Version 0.2.1 is an offline-validated preview with ARM32/ARM64 MPC packages and an optional macOS VST3. See [installation](docs/INSTALL.md). The native MPC adapter, touchscreen knobs/faders/switches, four original starting presets, host state persistence and a desktop VST3 are implemented. Spectrum graphs, Waves factory Bank presets, generic MIDI controller parameters and physical hardware validation remain pending. DSP control coverage does not establish sonic identity: measurable spectral and transient differences remain. There is no explicit sample delay; filter phase differs from IDX. The initial offline fit is provisional and has not been validated on music. No license has been selected yet.

The current waveform suite rejects equivalence in 208 of 248 comparisons. Version 0.2.1 improves priority behavior, but the measured differences require further DSP work.
