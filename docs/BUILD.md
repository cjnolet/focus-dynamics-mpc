# Build and test

The current engine is the zero-added-latency Live implementation. It needs C++17 and CMake 3.16+. No Waves installation or captured audio is required to build it or run the procedural CTests.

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
python3 "$MPC_SDK_DIR/tools/build.py" 'mpc/plugins/FOCUS Dynamics'
"$MPC_SDK_DIR/.sdk-tools/host_sim" 'mpc/plugins/FOCUS Dynamics/build/native/focus-dynamics.dylib' test --seconds 3
python3 "$MPC_SDK_DIR/tools/package.py" 'mpc/plugins/FOCUS Dynamics'
```

This builds native, ARM32 and ARM64, validates skins/identity, and packages `FreqHeads - VST - FOCUS Dynamics`. UID, parameter IDs/order and Knob FX mappings must remain stable. Local simulator timing is desktop CPU, not a device deadline. Hardware save/reload and CPU testing remain separate from the chosen local matching workflow.

## Desktop VST3

Supply JUCE 8; it is not downloaded or bundled:

```sh
cmake -S . -B build -DFOCUS_BUILD_PLUGIN=ON -DFOCUS_JUCE_SOURCE_DIR=/path/to/JUCE
cmake --build build --target FocusDynamics_VST3 --parallel
codesign --force --deep --sign - 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3'
codesign --verify --deep --strict 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3'
```

On this Mac the compiler additionally needs `CPLUS_INCLUDE_PATH=/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1` and the matching `-isystem` CMake flag. Other toolchains should use their normal configuration. A sanitizer build uses `-fsanitize=address,undefined -fno-omit-frame-pointer`, `-O1 -g` and, on this macOS platform, `ASAN_OPTIONS=detect_leaks=0`.

## Signal timing and wrapper verification

Enable `-DFOCUS_BUILD_AUTOMATION_TOOLS=ON` to build `focus_automation_core`. Measure raw onset/peak and reported latency without compensation or fitted offsets:

```sh
python tools/measure_latency.py --core build/libfocus_automation_core.dylib \
  --plugin 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3' \
  --report build/latency.json
```

This generates its own impulses and conditioned side probes at several rates/buffer sizes. Active peak movement is reported separately from fixed I/O latency. It does not measure MPC/audio-interface roundtrip.

Generate procedural wrapper inputs with `python tools/compare.py generate`, then run `tools/validate_vst3.py --plugin ... --exe build/focus_render`. It checks state, physical float mappings and parity, retaining original-request quantization residuals. The native ABI audit runs as `build/focus_native_automation <native-library>`. Quick Match has a separate host at `tools/verify_native_quickmatch.cpp`, taking a native library and optional expected version (`502`, or `501`/`500`/`402` for the archived baseline).

`tools/verify_vst3_live.py --help` replays all twelve local frozen Live captures through signed VST3/CAPI with their exact events and original physical requests. Supply the retained capture root, source root, plugin and core library. Captures are not distributed. The older `verify_reference`, gain-clock and Standard routing datasets remain historical and must not be represented as current Live identity gates.

The renderer accepts the twelve named physical controls and emits interleaved stereo float32. It reports zero processing latency in the new engine; there is no latency-removal buffer in its Live path. See [the independent validation](LIVE-INDEPENDENT-VALIDATION-0.5.0.md) for the prospective reference protocol and retained failures.


`tools/verify_vst3_adjustments.py` supports the local parameter-change plans, including every event, cold, late, declared SIDE/MID probe and target window. Canonical named `windows` and `target_windows` retain their original labels and bounds. It opens only FOCUS and requires a fresh report path so existing captures cannot be overwritten:

```sh
python tools/verify_vst3_adjustments.py --source-root . \
  --plan /local/HOLDOUT-FREEZE.json --run /local/RUN.json \
  --plugin 'build/FocusDynamics_artefacts/Release/VST3/FOCUS Dynamics.vst3' \
  --core-library build/libfocus_automation_core.dylib \
  --report build/live-adjustment-replay.json
```

Use `--expected-binary-sha256` and `--expected-core-sha256` to pin the compiled artifacts. `--prediction-key` additionally requires bit-exact core replay of that plan's frozen prediction. Leave it out when the plan has no prediction entries. Failures and missing windows stay in the scalar report; a failed gate returns a nonzero exit status. The required gates check wrapper/core consistency, optional frozen-prediction consistency, controls, latency and provenance. Reference sonic metrics and strict-preservation counts remain report-only; the separate frozen reference-acceptance scorer applies sonic improvement and regression limits. Reference arrays are local inputs and are not distributed.
