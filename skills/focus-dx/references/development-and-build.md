# Development and builds

Read `docs/BUILD.md` and `docs/DEVELOPMENT.md` in the current checkout.
Those guides remain authoritative. Run from the repository root and resolve
the automation directory from the files present:

```sh
if [ -f scripts/build_mpc.py ]; then
  focus_automation=scripts
elif [ -f tools/build_mpc.py ]; then
  focus_automation=tools
else
  printf '%s\n' 'Cannot find build_mpc.py; consult docs/BUILD.md.' >&2
  exit 1
fi
```

## Environment and shared infrastructure

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dsp-lab.txt
python -m dsp_lab --version
```

Use that Python for CMake and tests. Add the Pedalboard/reference host tools with
`python -m pip install -r "$focus_automation/requirements.txt"`.
The requirements file pins DSP Lab by full Git
commit; record its actual source and the numerical-library versions in new evidence.

All custom reusable infrastructure belongs in DSP Lab: host/I/O/signal/metric/
scheduling/provenance/inspection/cleanup and shared build/test/report automation. Reuse its APIs; add missing shared capabilities
there first, test them, then update the Focus pin through the task's authorized
review/publication workflow. Keep Focus-specific DSP and objectives here.
DSP Lab's generic comparison score does not replace Focus's acceptance criteria.

## MPC and tests

Use an external MPC Plugin Builder SDK checkout as described in the build guide:

```sh
python "$focus_automation/build_mpc.py" --sdk /path/to/mpc-plugin-builder-sdk
python "$focus_automation/validate_mpc_host.py" --sdk /path/to/mpc-plugin-builder-sdk \
  --plugin 'mpc/plugins/Focus DX/build/native/focus-dx.dylib'
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DPython3_EXECUTABLE="$(command -v python)" \
  -DFOCUS_MPC_SDK_DIR=/path/to/mpc-plugin-builder-sdk
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

The native library suffix is `.so` on Linux. The SDK packaging tool creates the
folder-copy ZIP. Use the selected `build_mpc.py` to preserve the reviewed floating-point
flags without editing the SDK. Native changes need both ARM builds; Mac-hosted
CPU measurements do not establish MPC deadlines.

## Matching experimental VST3

Use separately licensed **JUCE 8.0.12**, its reviewed source hash and RTTI:

```sh
cmake -S . -B build-desktop -DCMAKE_BUILD_TYPE=Release \
  -DPython3_EXECUTABLE="$(command -v python)" \
  -DFOCUS_BUILD_PLUGIN=ON -DFOCUS_EXPERIMENTAL_I100_FEEDBACK=ON \
  -DFOCUS_JUCE_SOURCE_DIR=/path/to/JUCE
cmake --build build-desktop --target FocusDynamics_VST3 --parallel
```

The default-OFF legacy feedback path is not the corrected matching path. The
experimental controller bridge retains mutex/host callbacks. Preserve wrapper
source/generator/output hash checks and generate only inside the build tree,
not the JUCE checkout. Helpers under the selected automation directory's
`vst3/i100/` subdirectory are active build inputs.

## Compatibility and validation boundaries

Both formats use `focus::Dynamics`; matching paths also share control history.
Test actual adapters after delivery, conversion, state or lifecycle changes.
Retain original requested values and effective current/next-block delivery.

The native ABI has 387 ordered IDs and a 15-field control-state contract: 14
retained settings plus cleared momentary Quick Match. The other 372 fields are
monitors. Ordinary state is v2 / 8,944 bytes with optional Output/H007 extensions.
Preserve those schemas, exact persisted tags, UID `FQsg`, four programs and VST3
class/bundle identities. The supported LOAD contract restores controls/H007 and
initializes new Frequency history; it is not uninterrupted hidden-history recall.
State checks should understand the source-defined extended formats and exclude
only explicit read-only monitoring fields.

Native acquisition assumes one audio actor and one serialized control writer;
unsupported overlapping control actors are rejected. Save may retry outside
audio. Do not extend a native acquisition guarantee to the VST3 bridge or
arbitrary concurrent writers.

Use the skin generator for UI changes. TUI JSON deliberately contains duplicate
keys; generic reserialization can corrupt it. The current skin uses native
image-free `Meter` caps, input `ColourBar` fills, directly gated output
rectangles, `GenericNoLabel` knobs and
`TrackAndThumb` gain/Tilt faders sharing
one small fixed cap image. Grid lines and frequency/dB labels are native; do not reintroduce
dynamic filmstrips or per-setting images. Native Plotter needs a vector
provider; scalar Parameter N is unsupported. Preserve
clipping, visibility, Q-Link direction and continuous touch surfaces. Curve
monitor IDs 15–198 retain their codec: normalized 1/242..241/242 maps to the
visible ±18 dB range, with 0/1 hidden as out-of-view sentinels. Keep remaining
static images below 16,384 pixels per side. Use direct gain/monitor bindings,
valid static-label bindings and native Focus behind editing surfaces. Spectrum
glow and inverse output masks are removed. Live spectrum publication must send
the exact floor even if its last decay step falls inside the update deadband.
A prior scalar-Plotter
prototype passed local emulation but failed on hardware;
offline previews and decoded-artwork arithmetic do not establish actual MPC
appearance, RAM or hardware acceptance. Legacy 13-parameter research probes
do not qualify the current 387-parameter adapter.

Run affected checks, including sanitizers/forced interleaving for ownership
changes. For audio tests, use DSP Lab's in-memory/casewise workspace and cleanup;
retain caller-owned inputs and durable scalar results, not a generated corpus.
