# FOCUS Dynamics MPC

FreqHeads FOCUS Dynamics is an experimental adaptive spectral dynamics effect intended for standalone MPC. Development uses an installed, licensed Waves IDX VST3 as a reference. FOCUS has an original DSP implementation and is not affiliated with Waves or Akai.

## Documentation

- [Controls and current capabilities](docs/USER_GUIDE.md)
- [Build and test](docs/BUILD.md)
- [Installation and native deployment status](docs/INSTALL.md)
- [IDX comparison and tuning](docs/COMPARISON.md)
- [Initial measurements](docs/measurements/2026-12-15.json)
- [Current structural engine and matching progress](docs/STRUCTURAL-ENGINE-0.4.0.md)
- [0.3 gain-control baseline](docs/GAIN-CONTROLS-0.3.0.md)
- [Spectral engine baseline](docs/SPECTRAL-ENGINE.md)
- [0.2.1 waveform verification baseline](docs/WAVEFORM-VERIFICATION.md)

## Build and test

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

CMake builds `focus_test`, `focus_gain_clock_test`, `focus_measured_dynamics_test` and `focus_render`. Optional targets build the desktop VST3 and verify the MPC adapter. The C++17 core uses a streaming sixteen-band analytic FIR bank, coherent-mid rectified detection, threshold-dependent compression, speed, knee, priority shaping, tilt, auto gain, parallel mix and a lookahead limiter. `process()` does not allocate memory. Call `prepare()` outside the audio thread and pass a parameter snapshot per block.

## Matching controls

The core, native MPC adapter, desktop VST3 and renderer use IDX's audio control names, units, defaults and ranges. The same settings JSON drives both processors; no Amount-to-Threshold or normalized-Tilt mapping is needed. Quick Match is a core action that updates Output. [The captured VST3 inventory](tools/settings/idx-parameters.json) records the installed reference's controls.

## Status

Version 0.4.0 is an offline-validated structural DSP preview for ARM32/ARM64 MPC and optional macOS VST3. It uses an original analytic FIR bank and continuously updated rectified dynamics. Audio control names/ranges/defaults, IDs/order, native UID FQsg and latency are preserved. Core/adapter tests, sanitizers, MPC builds and native/desktop wrapper checks pass. See [installation](docs/INSTALL.md).

Mean relative waveform error is 68.1% lower than 0.3 across the original 208 active comparisons. Both procedural music sets improve every clip, with mean error about 75% lower; the shelf set improves in aggregate with two regressions. Strict original checks pass 43/248, leaving 205 failures. Negative Tilt, selected Bell settings, stereo envelopes and limiting still differ. FOCUS is not sonically identical to IDX.

Latency remains 1343 samples at 44.1/48 kHz and 2687 at 96 kHz. Native controls, four original starting programs, state persistence and VST3 are implemented. New DSP/latency has not been tested on MPC hardware; separate UI-only builds used older DSP. Spectrum graphs, Waves factory presets, generic MIDI and recorded-music listening remain pending. No project source license has been selected. See [the structural report](docs/STRUCTURAL-ENGINE-0.4.0.md) for methods, regressions and validation scope.
