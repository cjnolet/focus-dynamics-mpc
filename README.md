# FOCUS Dynamics MPC

Early DSP prototype for an original adaptive frequency-dependent dynamics effect inspired by the workflow of IDX. Not affiliated with Waves or Akai.

## Build and test on a desktop
```sh
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
```

The C++17 core uses a complementary causal filter bank, stereo-linked band envelopes, relative spectral thresholds, smoothed attenuation, tilt, parallel mix and delta monitoring. No heap allocation in process(). Call prepare() outside the audio thread and pass a parameter snapshot per block. No lookahead or explicit sample delay; phase response is not linear.

## Status
This is a DSP-only initial version, not an installable MPC plugin. Open MPC ABI adapter, skin, Q-Link mapping, presets, state persistence, auto gain, HQ FFT mode, cross compilation and hardware validation remain to be implemented. The spectral heuristic is experimental and not a reproduction of proprietary IDX algorithms. No license has been selected yet.
