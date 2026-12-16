# Build and test

The portable C++17 core currently supports desktop development. A C++17 compiler and CMake 3.16+ are required. Native MPC and desktop VST3 builds are described below.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

CMake builds the DSP control tests and the raw PCM renderer. The renderer reads and writes interleaved stereo float32 at the specified sample rate. It processes 512-frame blocks, preserves a final short block and flushes/removes the declared DSP latency to retain the original frame count. Invalid parameter names, enum values and incomplete frames fail with an error.

For the reference/comparison tools:
```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r tools/requirements.txt
python tools/compare.py generate
python tools/compare.py candidate --settings tools/settings/idx-soft-threshold24.json --out measurements/focus-soft24
```

The same settings file can be passed to IDX; see [COMPARISON.md](COMPARISON.md). To render PCM directly:
```sh
build/focus_render --sample-rate 48000 --threshold -24 --auto_gain 'Manual ' --speed 10 --knee 'Soft ' < input.f32 > output.f32
```

All twelve audio parameters are accepted as named `--key value` pairs using [the IDX units and enum values](USER_GUIDE.md). Unspecified controls use IDX's reset defaults. The structural engine introduced in 0.4 retires the old `--calibration-*` fitting hooks. Historical coefficient fitting requires an archived pre-0.4 renderer; these hooks were never plugin controls.

On the development Mac, AppleClang could not find its standard library headers although they existed in the SDK. This local configuration worked:
```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  '-DCMAKE_CXX_FLAGS=-isystem /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1'
```

That path is a local toolchain workaround, not a portable project requirement. The normal CMake configuration should be used on other systems. Physical MPC CPU, touchscreen behavior and project recall still require device validation.

## Native MPC package

The repository includes an adapter at `mpc/plugins/FOCUS Dynamics`. Supply an external MPC Plugin SDK checkout:
```sh
export MPC_SDK_DIR=/path/to/mpc-plugin-builder-sdk
python3 "$MPC_SDK_DIR/tools/build.py" 'mpc/plugins/FOCUS Dynamics'
"$MPC_SDK_DIR/.sdk-tools/host_sim" 'mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib' test --seconds 3
python3 "$MPC_SDK_DIR/tools/package.py" 'mpc/plugins/FOCUS Dynamics'
```

The SDK generates native, ARM32 and ARM64 builds and validates the skins and package identity. If a sandbox blocks Zig's normal cache, set `ZIG_GLOBAL_CACHE_DIR` and `ZIG_LOCAL_CACHE_DIR` to writable task directories. The adapter includes the shared core directly; keep the repository layout intact when building. The core/adapter parity test is optional:
```sh
cmake -S . -B build -DFOCUS_MPC_SDK_DIR="$MPC_SDK_DIR"
cmake --build build --target focus_test focus_gain_clock_test focus_measured_dynamics_test focus_routing_observed_test focus_mpc_test
ctest --test-dir build --output-on-failure
```

## Desktop VST3 for reference testing

Supply a JUCE 8 checkout; it is not bundled or automatically downloaded:
```sh
cmake -S . -B build -DFOCUS_BUILD_PLUGIN=ON -DFOCUS_JUCE_SOURCE_DIR=/path/to/JUCE
cmake --build build --target FocusDynamics_VST3 --parallel
```

On the development Mac, setting `CPLUS_INCLUDE_PATH` to the SDK's `usr/include/c++/v1` was also necessary for JUCE's helper sub-build. The VST3 uses the same audio control IDs, names, enum strings, units and defaults as the renderer. The UI uses a generic parameter panel and Quick Match button. Host save/restore uses the audio parameter state tree. Native MPC uses the lightweight SDK wrapper and generated touchscreen skins, not JUCE.

On macOS, seal and verify the final bundle after JUCE's manifest helper finishes, before packaging or installing it:
```sh
codesign --force --deep --sign - 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3'
codesign --verify --deep --strict 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3'
```

The 0.3.0 regression suite includes sparse observed IDX startup/clock ratios alongside steady routing, Auto Gain, variable-block, reset and allocation checks. See [the gain-control report](GAIN-CONTROLS-0.3.0.md) for the fresh-stream reference protocol; dynamic captures must not reuse the static capture helper's initial reset/latency flush.

## Actual-wrapper automation

The native ABI host is built on Unix when `FOCUS_MPC_SDK_DIR` is supplied. Build the native plugin with the SDK first, then run:
```sh
cmake --build build --target focus_native_automation
build/focus_native_automation 'mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib'
```

For VST3 streaming replay, enable the small offline C API library and point the verifier at locally preserved gain reference datasets:
```sh
cmake -S . -B build -DFOCUS_BUILD_AUTOMATION_TOOLS=ON
cmake --build build --target focus_automation_core
python tools/verify_vst3_automation.py \
  --plugin 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3' \
  --core-library build/libfocus_automation_core.dylib \
  --measurements-root measurements \
  --report build/vst3-automation.json
```

The datasets `gain-hard-offgrid-v024` and `gain-chain-holdout-v024` contain local NPY captures and manifests; licensed reference audio is not distributed. Linux uses the built `.so` core library. The verifier checks fresh streaming, reference/input hashes, parameter readbacks, latency, exact event boundaries, wrapper/core parity and buffers 37/512. It requires the nine below-onset Hard gain-stage gates to pass; Soft/limiter reference differences remain diagnostic and are reported separately. It never loads or modifies the installed IDX plugin.


The active-control and precision collection can also be replayed against the signed bundle. Supply the local capture roots used by the measurement reports:
```sh
python tools/verify_vst3_active_automation.py \
  --plugin 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3' \
  --core-library build/libfocus_automation_core.dylib \
  --full-audio-root /path/to/local/full-audio-captures \
  --control-root /path/to/local/control-captures \
  --include-zero-edge --include-static-neutral \
  --include-neutral-discriminators --include-threshold-precision \
  --report build/vst3-active-automation.json
```

Run `--help` for capture layout options and optional binary-hash pinning. This verifier retains captured event boundaries and latency, checks wrapper/core parity, and reports the remaining IDX residuals. It does not load IDX. The 0.4 measured-dynamics test uses sparse observed anchors with tolerances for remaining filter error; passing these regression guards does not establish sonic identity.


The routing-specific actual-wrapper replay also accepts locally retained references and frozen predictions:
```sh
python tools/verify_vst3_routing.py \
  --capture-root /path/to/external/routing-stage-20261216/holdout \
  --source-root . \
  --plugin 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3' \
  --core-library build/libfocus_automation_core.dylib \
  --report build/vst3-routing.json
```

Use `--help` for optional binary, helper and manifest hash pins. It checks all eight routing holdouts and their segments using original requested physical controls, captured buffer/event boundaries, correct static/streaming latency handling, readbacks, signature and before/after file hashes. Reference arrays remain external and are never written into the report.
