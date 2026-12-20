# Historical 1.0 build reference

These technical notes describe the released FOCUS Dynamics 1.0.0 build. For the current Focus DX 1.1.0 source, use the [build guide](../BUILD.md). Product names and paths in the historical commands below refer to 1.0.0.

# Build and test

The current engine is the zero-added-latency Live implementation. It needs C++17, CMake 3.16+, and Python 3 for the temporary test runner. No Waves installation or captured audio is required to build it or run the procedural CTests.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

The default suite covers Live contracts and sparse observed control anchors. Supplying `-DFOCUS_MPC_SDK_DIR=/path/to/mpc-plugin-builder-sdk` adds the native adapter test and `focus_native_automation`. Adapter tests separately gate physical parameter roundtrips, then require bit-exact DSP wiring at the exposed values. They do not alter IDX reference requests.

The four older Standard goldens are archived unchanged. To run them, explicitly provide `-DFOCUS_STANDARD_TEST_INCLUDE_DIR=/path/to/frozen-0.4.2/include`; see `tests/archive/standard-0.4.2/README.md`. They must not run against the new Live headers. Their delay constants are historical tests, not processing delays in the current product.

## MPC native and ARM builds

Supply an external MPC Plugin SDK checkout:

```sh
export MPC_SDK_DIR=/path/to/mpc-plugin-builder-sdk
python3 scripts/build_mpc.py --sdk "$MPC_SDK_DIR" --verbose
python3 scripts/validate_mpc_host.py --sdk "$MPC_SDK_DIR" \
  --plugin 'mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib'
python3 "$MPC_SDK_DIR/scripts/package.py" 'mpc/plugins/FOCUS Dynamics'
```

The commands above build native, ARM32 and ARM64, validate skins/identity, and package `FreqHeads - VST - FOCUS Dynamics`. The owned build entry point adds contraction-off, no-fast-math and IEEE-denormal flags to the loaded SDK builder in memory, matching the reviewed native recipe without editing the SDK checkout. The validated toolchain is Clang/Zig; other toolchains require separate qualification. UID, parameter IDs/order and Knob FX mappings must remain stable. The host adapter checks all fifteen persistent controls while excluding named, nonautomatable meter/curve/spectrum outputs from saved-value equality. The unmodified SDK simulator treats four live meter updates as state failures; retain that diagnostic separately. Quick Match is a momentary action whose readback and saved value return to zero, as checked by the native automation audit. Local simulator timing is desktop CPU, not a device deadline. Hardware save/reload and CPU testing remain separate from the chosen local matching workflow.

## Desktop VST3

The current sample-exact experiment has a reproducible, explicit `FOCUS_EXPERIMENTAL_I100_FEEDBACK=ON` build option. It defaults OFF; see [the integration and qualification limits](../I100-BUILDABLE-INTEGRATION.md). The MPC 1.0.0 release leaves this desktop experiment opt-in and does not ship a desktop binary.

This experimental checkpoint was reviewed against **JUCE 8.0.12**; JUCE is not downloaded or bundled. Its VST3 client source must have SHA-256 `16031325b31be2e32b23689f07338bd6c631941475b9bbf87d176d1f2565c202`. A matching version label alone is insufficient: source contents and line endings are part of the pin. A different source revision requires review and an intentional pin update; configuration rejects it automatically.

FOCUS generates its target-scoped wrapper into the build tree, outside the JUCE checkout. Only history-aware parameters opt into bit-exact normalized delivery. The original JUCE checkout and its interface target remain unchanged, and ordinary parameters retain JUCE's approximate-equality behavior. RTTI must remain enabled for the marker lookup. The generated upstream implementation is a disposable build artifact and is excluded from this repository. The hardened generator rejects output anywhere inside the resolved JUCE checkout and refuses to overwrite different existing content.

Use a separate build directory:

```sh
cmake -S . -B build -DFOCUS_BUILD_PLUGIN=ON -DFOCUS_JUCE_SOURCE_DIR=/path/to/JUCE
cmake --build build --target FocusDynamics_VST3 --parallel
codesign --verify --deep --strict 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3'
```

On the measured Mac the compiler additionally needs `CPLUS_INCLUDE_PATH=/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1` and the matching `-isystem` CMake flag. Other toolchains should use their normal configuration. A sanitizer build uses `-fsanitize=address,undefined -fno-omit-frame-pointer`, `-O1 -g` and, on this macOS platform, `ASAN_OPTIONS=detect_leaks=0`.

The macOS post-build finalizer runs after JUCE manifest generation, validates strict JSON and identity, then applies the ad-hoc signature. These build checks do not establish sonic identity. The reviewed full build and actual public-host tests were macOS arm64; other desktop platforms remain unqualified for this wrapper change. See [the experimental checkpoint](../EXPERIMENTAL-IDX-LIVE-H100.md).

## Signal timing and wrapper verification

Enable `-DFOCUS_BUILD_AUTOMATION_TOOLS=ON` to build `focus_automation_core`. Measure raw onset/peak and reported latency without compensation or fitted offsets:

```sh
python scripts/measure_latency.py --core build/libfocus_automation_core.dylib \
  --plugin 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3' \
  --report build/latency.json
```

This generates its own impulses and conditioned side probes at several rates/buffer sizes. Active peak movement is reported separately from fixed I/O latency. It does not measure MPC/audio-interface roundtrip.

Run `python scripts/validate_vst3.py --plugin ... --exe build/focus_render` directly. It generates one deterministic probe at a time in memory; no pre-generated WAV corpus is needed. `--inputs` optionally reads existing local fixtures without changing them. It checks state, physical float mappings and parity, retaining original-request quantization residuals. The native ABI audit runs as `build/focus_native_automation <native-library>`. Current 387-parameter Quick Match checks use the configured `focus_quickmatch_notifications_test` and `focus_live_quickmatch_test` targets, together with the current native automation and meter-aware host checks above. `scripts/verify_native_quickmatch.cpp` is historical 13-parameter tooling for older versions; do not use it to qualify the 1.0.0 native adapter.

`scripts/verify_vst3_live.py --help` replays all twelve local frozen Live captures through signed VST3/CAPI with their exact events and original physical requests. Supply the retained capture root, source root, plugin and core library. Captures are not distributed. The older `verify_reference`, gain-clock and Standard routing datasets remain historical and must not be represented as current Live identity gates.

The renderer accepts the twelve named physical controls and emits interleaved stereo float32. It reports zero processing latency in the new engine; there is no latency-removal buffer in its Live path. See [the independent validation](../LIVE-INDEPENDENT-VALIDATION-0.5.0.md) for the prospective reference protocol and retained failures.

CTest runs each compiled case through an owned temporary workspace, removed on success or failure before the next case. See [test audio lifecycle](../TEST-AUDIO.md).

The default `focus_live_stability_test` streams its own bounded colored noise in 128-frame blocks at 44.1/48/96 kHz and checks for a late self-generated power burst. It creates no audio files or persistent corpus and needs no NumPy/SciPy runtime. The test uses GCC/Clang unsigned 128-bit arithmetic for its small procedural generator; it is outside the MPC plugin runtime. See [the stability validation](../LIVE-STABILITY-100-EXPERIMENTS.md).
