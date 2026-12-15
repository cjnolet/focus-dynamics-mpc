# FOCUS Dynamics MPC

FOCUS Dynamics is an experimental adaptive spectral dynamics effect intended for standalone MPC. It aims to reduce dominant spectral energy and masking while preserving musical dynamics, using an original implementation inspired by the workflow of IDX. Not affiliated with Waves or Akai.

## Documentation
- [User guide: what it does, controls and mixing examples](docs/USER_GUIDE.md)
- [Build and test instructions](docs/BUILD.md)
- [Installation and native deployment status](docs/INSTALL.md)
- [Waves IDX comparison and tuning](docs/COMPARISON.md)

## Build and test on a desktop
```sh
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
```

The C++17 core uses a complementary causal filter bank, stereo-linked band envelopes, relative spectral thresholds, smoothed attenuation, tilt, parallel mix and delta monitoring. No heap allocation in process(). Call prepare() outside the audio thread and pass a parameter snapshot per block. No lookahead or explicit sample delay; phase response is not linear.

## Status
Version 0.1.0 is a DSP-only prototype, not an installable MPC plugin. Open MPC ABI adapter, skin, Q-Link mapping, presets, state persistence, auto gain, HQ FFT mode, cross compilation and hardware validation remain to be implemented. Build and reference comparison have not been verified in this environment. The spectral heuristic is experimental and not a reproduction of proprietary IDX algorithms. No license has been selected yet.
