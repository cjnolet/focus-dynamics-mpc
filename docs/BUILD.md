# Build Focus DX from source

These steps build **Focus DX 1.2.0**. To install a download, use the [installation guide](INSTALL.md). Official MPC downloads use the optimized CPU profile described below.

## What you need

- Git and Python 3.9 or later.
- CMake 3.16 or later and a C++17 compiler for the local checks. On macOS, install Xcode Command Line Tools.
- The [MPC Plugin Builder SDK](https://github.com/inmusic-software/mpc-plugin-builder-sdk). Its build tools set up the Zig cross compiler on first use; follow the SDK's setup instructions for your computer.

The commands below run from a terminal and have been verified on macOS.

## Get the source

```sh
git clone https://github.com/freqheads/focus-dx-mpc.git
cd focus-dx-mpc
git clone https://github.com/inmusic-software/mpc-plugin-builder-sdk.git ../mpc-plugin-builder-sdk
```

If you already have the SDK, use its location instead of `../mpc-plugin-builder-sdk` below.

## Set up the development environment

Development checks and measurements use pinned [FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab).
Set up one environment from the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dsp-lab.txt
python -m dsp_lab --version
```

On Windows, activate with `.venv\Scripts\Activate.ps1`. DSP Lab supplies shared
experiment infrastructure; the MPC SDK still supplies the plugin compiler and cross-build tools.
If CMake is not already on your PATH, install it in this environment with
`python -m pip install cmake`.

## Build the MPC plugin

```sh
python3 scripts/build_mpc.py --sdk ../mpc-plugin-builder-sdk
```

This builds the plugin for both MPC processor families and creates:

```text
mpc/plugins/Focus DX/build/FreqHeads - VST - Focus DX/
```

Check the local build before installing it:

```sh
python3 scripts/validate_mpc_host.py --sdk ../mpc-plugin-builder-sdk \
  --plugin 'mpc/plugins/Focus DX/build/native/focus-dx.dylib'
```

The native test library uses `.so` on Linux instead of `.dylib`.

To make a ZIP for folder-copy installation:

```sh
python3 ../mpc-plugin-builder-sdk/tools/package.py 'mpc/plugins/Focus DX'
```

The ZIP appears at `mpc/plugins/Focus DX/dist/focus-dx-1.2.0-mpc.zip`. Follow the [installation guide](INSTALL.md) for the folder from your build, named `FreqHeads - VST - Focus DX`. The plain command above uses the standard CPU profile; enable the optimized profile below to reproduce the release selection.

## Run the local checks

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DPython3_EXECUTABLE="$(command -v python)" \
  -DFOCUS_MPC_SDK_DIR=../mpc-plugin-builder-sdk
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

The skin uses native image-free `Meter` caps, input `ColourBar` fills and
output rectangles, `GenericNoLabel` knobs,
and `TrackAndThumb` faders for Tilt and input/output gain. All three faders share
one tiny, fixed cap image. Spectrum bars are separated by gaps; grid lines and
frequency/dB markings use native components. Static buttons, branding and the
page background retain their PNG artwork. The skin checks cover parameter bindings, graph clipping,
meter/gain calibration, touch direction and the remaining image dimensions;
dynamic filmstrips are no longer part of the skin.

Native Plotter requires a vector data provider and cannot draw these scalar
VST monitors. Check actual rendering, focus/touch behavior,
save/reload and resource use on an MPC before qualifying the new interface.
The offline preview approximates host drawing and theme; it is not an MPC
screenshot. See [Development](DEVELOPMENT.md#native-interface-and-artwork-budget)
for the decoded-artwork estimate and validation boundaries.

Keep the test report if you need help with a failed build. Installation and project save/reload on your own MPC are separate checks.

## Optional desktop VST3

The desktop version is an experimental source build and is not included in the MPC download. It requires CMake 3.22 or later and [JUCE 8.0.12](https://github.com/juce-framework/JUCE/tree/8.0.12), obtained under JUCE's license. Use a fresh build directory for the renamed plugin:

```sh
cmake -S . -B build-desktop -DCMAKE_BUILD_TYPE=Release \
  -DPython3_EXECUTABLE="$(command -v python)" \
  -DFOCUS_BUILD_PLUGIN=ON -DFOCUS_EXPERIMENTAL_I100_FEEDBACK=ON \
  -DFOCUS_JUCE_SOURCE_DIR=/path/to/JUCE
cmake --build build-desktop --target FocusDynamics_VST3 --parallel
```

On macOS, the bundle is `build-desktop/FocusDynamics_artefacts/Release/VST3/Focus DX.vst3`. The build validates and signs it locally. Its internal build target remains `FocusDynamics_VST3`; the plugin appears as **Focus DX** in the host.

The command above selects the experimental matching path, which shares the MPC input-history implementation and audio engine. The feedback option remains off by default in CMake; omitting it builds the legacy desktop delivery path, which is not qualified for the corrected combined-control behavior. The VST3 host/controller notification bridge remains experimental and is not covered by the native audio callback's bounded-operation checks.

When a project or preset loads, both matching formats restore the visible controls and existing Priority/Tilt/Mix state, then initialize the new frequency-delivery history from those recalled controls. This is functional recall, not uninterrupted continuation of private feedback history or a claim of identical state behavior in other products.

See [Development](DEVELOPMENT.md) for compiler/hash constraints and contribution
boundaries, and [Validation](VALIDATION.md) for comparison results and limits.

## Diagnostic MPC CPU build

Use the optional [CPU measurement build](MPC_CPU_PROFILE.md) to record callback,
core and worker timings on standalone hardware. Timing overhead is retained;
this opt-in build adds no controls and does not change audio or the normal build.


## Optimized CPU build used by the MPC release

The [performance guide](PERFORMANCE.md#opt-in-approximate-cpu-profile) records
sound bounds, measured host savings and remaining MPC/listening limits. Official
MPC downloads select this compile-time profile:

```sh
python scripts/build_mpc.py --sdk ../mpc-plugin-builder-sdk --optimization O3 --approximate-cpu
```

For a matching desktop build, add `-DFOCUS_APPROXIMATE_CPU=ON` to the VST3 CMake
command above. Keep `FOCUS_EXPERIMENTAL_I100_FEEDBACK=ON` for the matching
parameter-delivery path. The CPU profile defaults OFF in both entry points;
it adds no preset controls. Native and desktop comparisons require the same
profile selection. Rebuild fully when changing it. Selecting this source option
alone does not establish hardware qualification.

## Package an OpenMPC release

Use the current OpenMPC catalog tools for the per-CPU archives and installer
templates. The 1.2.0 package was prepared with
`open-mpc/mpc-vst-plugins@6f8007e613e5eeba1deabe9839a001fff5da3277`.
After the optimized MPC build above, run from the Focus repository:

```sh
python /path/to/mpc-vst-plugins/tools/sdk_release.py \
  'mpc/plugins/Focus DX/build/FreqHeads - VST - Focus DX' \
  --version 1.2.0 --id focus-dynamics --repo freqheads/focus-dx-mpc \
  --license MIT --asset-name FOCUS-Dynamics \
  --requires 'MPC OS 3.10.1 or later' --min-os 3.10.1 \
  --retire 'FreqHeads - VST - FOCUS Dynamics' -o dist
python /path/to/mpc-vst-plugins/tools/sdk_zip.py \
  dist/FOCUS-Dynamics-1.2.0-mpc-sdk.zip \
  dist/FOCUS-Dynamics-1.2.0-mpc-armv7.zip \
  dist/FOCUS-Dynamics-1.2.0-mpc-aarch64.zip
```

Keep the stable catalog ID, UID and legacy asset stem across the product rename.
Validate each CPU ZIP with the current catalog's `catalog_check.py --catalog
--require-portable --expect-id focus-dynamics --expect-repo
freqheads/focus-dx-mpc --json`, and run its `install_smoke.py` before publishing.
Include the Focus, DSP Lab, MPC SDK and OpenMPC installer license notices.
The source checkout's `tested.json` must record only actual version-specific
hardware results; a successful local build is not a device test.

After uploading the exact archives and a `SHA256SUMS` file to a draft release,
run the **MPC release package checks** workflow with that tag. It downloads the
archives and runs the catalog checks plus install/upgrade/uninstall smoke tests
on Ubuntu. The local Mac smoke test reaches a Linux `/proc/mounts` lookup and
does not complete; this is separate from the native macOS plugin host tests.
Publish the release after the Linux package checks pass.
