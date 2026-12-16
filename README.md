# FOCUS Dynamics MPC

FreqHeads FOCUS Dynamics is an experimental adaptive spectral dynamics effect intended for standalone MPC. Development uses an installed, licensed Waves IDX VST3 as a reference. FOCUS has an original DSP implementation and is not affiliated with Waves or Akai.

## Documentation

- [Controls and current capabilities](docs/USER_GUIDE.md)
- [IDX behavior and workflow acceptance](docs/BEHAVIOR-ACCEPTANCE.md)
- [Build and test](docs/BUILD.md)
- [Installation and native deployment status](docs/INSTALL.md)
- [IDX comparison and tuning](docs/COMPARISON.md)
- [Initial measurements](docs/measurements/2026-12-15.json)
- [Current limiter Mix routing correction](docs/LIMITER-MIX-0.4.2.md)
- [0.4.1 window/grid correction](docs/WINDOW-GRID-0.4.1.md)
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

CMake builds `focus_test`, `focus_gain_clock_test`, `focus_measured_dynamics_test`, `focus_routing_observed_test` and `focus_render`. Optional targets build the desktop VST3 and verify the MPC adapter. The C++17 core uses a streaming sixteen-band analytic FIR bank, coherent-mid rectified detection, threshold-dependent compression, speed, knee, priority shaping, tilt, auto gain, parallel mix and a lookahead limiter. `process()` does not allocate memory. Call `prepare()` outside the audio thread and pass a parameter snapshot per block.

## Matching controls

The core, native MPC adapter, desktop VST3 and renderer use IDX's audio control names, units, defaults and ranges. The same settings JSON drives both processors; no Amount-to-Threshold or normalized-Tilt mapping is needed. Quick Match is a core action that updates Output. [The captured VST3 inventory](tools/settings/idx-parameters.json) records the installed reference's controls.

## Status

Version 0.4.2 is an experimental DSP preview for ARM32/ARM64 MPC and optional macOS VST3. It corrects partial-Mix routing around the existing limiter, preserving the controls, IDs/order, UID FQsg, state and latency. All eight independent new routing cases improve in relative RMS and peak error; none yet passes the strict waveform gate.

The original 248 comparison metrics and 96 procedural metrics remain unchanged from 0.4.1. There are 46 strict original passes and 202 failures. Tilt/Priority, limiter shape and Bypass transitions remain approximate; exact Quick Match GUI behavior is unverified. FOCUS is not sonically identical to IDX. See [the routing report](docs/LIMITER-MIX-0.4.2.md) and [workflow acceptance](docs/BEHAVIOR-ACCEPTANCE.md).

Latency remains 1343 samples at 44.1/48 kHz and 2687 at 96 kHz. Native controls, four original starting programs, state persistence and VST3 are implemented. New DSP/latency has not been tested on MPC hardware; separate UI-only builds used older DSP. Spectrum/reduction graphs, a draggable Priority handle, live Quick Match feedback and recorded-music listening remain pending. No project source license has been selected.
