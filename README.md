# FOCUS Dynamics MPC

FreqHeads FOCUS Dynamics is an experimental adaptive spectral dynamics effect intended for standalone MPC. Development uses an installed, licensed Waves IDX VST3 as a reference. FOCUS has an original DSP implementation and is not affiliated with Waves or Akai.

## Documentation

- [Controls and current capabilities](docs/USER_GUIDE.md)
- [IDX behavior and workflow acceptance](docs/BEHAVIOR-ACCEPTANCE.md)
- [Build and test](docs/BUILD.md)
- [Installation and native deployment status](docs/INSTALL.md)
- [IDX comparison and tuning](docs/COMPARISON.md)
- [Initial measurements](docs/measurements/2026-12-15.json)
- [Current window/grid correction and matching progress](docs/WINDOW-GRID-0.4.1.md)
- [0.4 structural engine baseline](docs/STRUCTURAL-ENGINE-0.4.0.md)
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

Version 0.4.1 is an offline DSP preview for ARM32/ARM64 MPC and optional macOS VST3. It corrects the analytic synthesis grid and Kaiser window, preserving audio controls, IDs/order, native UID FQsg and latency. The fresh 24-case comparison improves every case, with mean waveform error 94.5% below 0.4. An additional disclosed 24 cases improve or remain unchanged.

The original 248-case mean improves from 0.0127758 to 0.0091132; 46 pass the strict gate and 202 still fail. Forty-one individual original comparisons regress, along with some procedural music/shelf clips. Tilt, selected Priority settings, stereo envelopes and limiting still differ. FOCUS is not sonically identical to IDX. See [the window/grid report](docs/WINDOW-GRID-0.4.1.md) for all regressions and validation scope.

Latency remains 1343 samples at 44.1/48 kHz and 2687 at 96 kHz. Native controls, four original starting programs, state persistence and VST3 are implemented. New DSP/latency has not been tested on MPC hardware; separate UI-only builds used older DSP. Spectrum graphs, Waves factory presets, generic MIDI and recorded-music listening remain pending. No project source license has been selected.
