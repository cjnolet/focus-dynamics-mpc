# Build Focus DX from source

For Python-based checks and measurements, first install the pinned
[DSP Lab experiment tools](DSP_LAB.md). Use that environment for the commands
below; DSP Lab does not replace the plugin compiler or MPC SDK.

These steps build the current **1.1.0 source**, which is not yet released. To install the existing 1.0.0 download, use the [installation guide](INSTALL.md). That release is named **FOCUS Dynamics**.

## What you need

- Git and Python 3.9 or later.
- CMake 3.16 or later and a C++17 compiler for the local checks. On macOS, install Xcode Command Line Tools.
- The [MPC Plugin Builder SDK](https://github.com/inmusic-software/mpc-plugin-builder-sdk). Its build tools set up the Zig cross compiler on first use; follow the SDK's setup instructions for your computer.

The commands below run from a terminal and have been verified on macOS.

## Get the source

```sh
git clone https://github.com/cjnolet/focus-dynamics-mpc.git
cd focus-dynamics-mpc
git clone https://github.com/inmusic-software/mpc-plugin-builder-sdk.git ../mpc-plugin-builder-sdk
```

If you already have the SDK, use its location instead of `../mpc-plugin-builder-sdk` below.

## Build the MPC plugin

```sh
python3 tools/build_mpc.py --sdk ../mpc-plugin-builder-sdk
```

This builds the plugin for both MPC processor families and creates:

```text
mpc/plugins/Focus DX/build/FreqHeads - VST - Focus DX/
```

Check the local build before installing it:

```sh
python3 tools/validate_mpc_host.py --sdk ../mpc-plugin-builder-sdk \
  --plugin 'mpc/plugins/Focus DX/build/native/focus-dx.dylib'
```

The native test library uses `.so` on Linux instead of `.dylib`.

To make a ZIP for folder-copy installation:

```sh
python3 ../mpc-plugin-builder-sdk/tools/package.py 'mpc/plugins/Focus DX'
```

The ZIP appears at `mpc/plugins/Focus DX/dist/focus-dx-1.1.0-mpc.zip`. Follow the [installation guide](INSTALL.md) for the folder from your build, named `FreqHeads - VST - Focus DX`. This is a local source build, not a published 1.1.0 release.

## Run the local checks

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DFOCUS_MPC_SDK_DIR=../mpc-plugin-builder-sdk
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

The skin tests check that every PNG stays below 16,384 pixels per side. The curve and gain/meter filmstrips are split into spatial tiles that retain every animation frame and the original pixels; gain faders use one continuous drag surface across the tiles. These checks run without Pillow.

Keep the test report if you need help with a failed build. Installation and project save/reload on your own MPC are separate checks.

## Optional desktop VST3

The desktop version is an experimental source build and is not included in the MPC download. It requires CMake 3.22 or later and [JUCE 8.0.12](https://github.com/juce-framework/JUCE/tree/8.0.12), obtained under JUCE's license. Use a fresh build directory for the renamed plugin:

```sh
cmake -S . -B build-desktop -DCMAKE_BUILD_TYPE=Release \
  -DFOCUS_BUILD_PLUGIN=ON -DFOCUS_JUCE_SOURCE_DIR=/path/to/JUCE
cmake --build build-desktop --target FocusDynamics_VST3 --parallel
```

On macOS, the bundle is `build-desktop/FocusDynamics_artefacts/Release/VST3/Focus DX.vst3`. The build validates and signs it locally. Its internal build target remains `FocusDynamics_VST3`; the plugin appears as **Focus DX** in the host.

For advanced compiler troubleshooting and the previous build setup, see the [historical build reference](reference/BUILD-DETAILS-1.0.md).
