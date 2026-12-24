# Developing Focus DX

This guide covers Focus DX 1.2.0 source. Use the [build guide](BUILD.md) for compiler, SDK, packaging and installation prerequisites. [Validation](VALIDATION.md) separates current evidence from remaining limits; [Experiment history](EXPERIMENTS.md) explains objectives and historical results. Plugin users do not need the experiment tools to install the released MPC package.

## Use the shared experiment tools

All custom reusable infrastructure **must use the pinned [FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab)**: plugin hosting, signal generation, audio and file I/O, native transport, metrics, scheduling, provenance, inspection, temporary workspaces, cleanup and reusable build/test/report automation. Established tools such as CMake, JUCE, the MPC SDK and plotting libraries remain external dependencies; custom shared glue belongs in DSP Lab. Focus owns its DSP, parameter semantics, probe recipes, acceptance criteria and plugin-specific adapters. A Focus entry point may assemble those pieces; it must not duplicate their generic implementation.

When a generic capability is missing, implement, test and publish it in DSP Lab first. Then update `requirements-dsp-lab.txt` to the reviewed full commit and run the affected Focus checks. Do not copy library code into this repository or create a parallel local framework. Preserve existing evidence under its original tooling pin.

From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dsp-lab.txt
python -m dsp_lab --version
```

Windows activation is `.venv\Scripts\Activate.ps1`. Install `scripts/requirements.txt` in the same environment when using the desktop/reference host tools. Give CMake that Python through `Python3_EXECUTABLE`; configuration checks that DSP Lab imports. DSP Lab needs no C++ build and does not replace the MPC SDK or plugin compiler. Its [usage](https://github.com/freqheads/dsp-lab/blob/main/docs/USAGE.md) and [contributor guide](https://github.com/freqheads/dsp-lab/blob/main/docs/DEVELOPING.md) document shared capabilities.

See [ARM backend applicability](ARM_OPTIMIZATION.md) before selecting optional
CMSIS-DSP kernels. Their availability does not change Focus's filter recurrence,
arithmetic policy or active runtime backend.

## One engine, explicit adapter responsibilities

`include/focus/dynamics.hpp` supplies `focus::Dynamics` to both formats. Shared codecs and `control_delivery.hpp` preserve the order and history of requested controls. The MPC SDK adapter is `mpc/plugins/Focus DX/src/FocusDynamics.cpp`; the JUCE desktop adapter is `plugin/processor.cpp`. Input trim, native UI publication and host notifications remain adapter responsibilities.

The H007 codec in `include/focus/history_native.hpp` retains Priority, Tilt and Mix history. A public normalized knob value and the value delivered to DSP are not always interchangeable: conversion order, rounding and suppressed updates matter. Preserve those distinctions rather than reconstructing every history from the latest visible value.

Frequency delivery likewise separates the requested value for the current audio block from feedback that may affect a later block. Both matching adapters use the shared model; their host queues, parameter conversions and notification bridges still differ. Changing these paths requires adapter tests, not only a bare-core render. Add no compensating audio delay to hide a control-delivery error. Reported buffering latency and frequency-dependent filter timing are separate measurements.

## Preserve native identity and state

Keep manufacturer `FreqHeads`, UID `FQsg`, all **387 ordered native parameter IDs**, four programs and the **15-field control-state contract**. This includes 14 retained settings and Quick Match, a momentary action that saves cleared. The other 372 fields publish meters, curve and spectrum values.

The ordinary version-2 native state envelope is **8,944 bytes**. Existing Output-authority and H007 extensions can make it longer. Validate the supported schema before restoring; preserve extensions and exact persisted tags. The codecs in `include/focus/` define accepted full and partial state forms.

State/program loads require quiescent lifecycle boundaries. They recall controls and existing Priority/Tilt/Mix state, then initialize the new frequency-delivery history from recalled controls. This is functional recall, not uninterrupted private-history continuation or compatibility with another product's saved state. Partial loads that omit Frequency preserve its committed value; invalid program IDs are no-ops. Keep the desktop state tags and existing `FOCUS_*` configuration names stable too.

## Respect thread and build boundaries

The next build aligns gain controls and meter displays at -60..+12 dB. Native
v1/v2 state retains its envelope and IDs; the SDK migrates ordinary gains using
their stored physical value. The Output exact-gain extension is rebound only
after validating its legacy normalized/physical association. Older values above
+12 dB clamp to the new maximum. Desktop XML saves `focus_gain_range="2"` and
validates older Output extensions against the previous range before rebinding
them. New states keep strict new-range validation. None of this migrates host
automation lanes that contain only normalized positions; those need review.

The callback-batching preservation probe now requests Output gains in the
common -30..+12 dB interval in both revisions. It still requires exact output,
with no fitted gain/delay or relaxed tolerance. New endpoints and legacy-state
clamping have separate native/desktop tests. Historical experiment reports and
their original source/metric hashes are unchanged; their old +24 dB cohort is
not retroactively claimed to match the new gain-limit contract.

The native control path supports one serialized, non-reentrant external writer. Unsupported overlapping actors are rejected. Audio acquisition uses bounded operations and retains a previous coherent image when acquisition conflicts; it does not wait for the writer. The added acquisition path introduces no host calls, SDK setters, locks or retry loops. Non-audio save snapshots may retry and can starve during continuous edits. UI notifications run through the existing worker, which joins before destruction.

For the matching desktop path, enable `FOCUS_EXPERIMENTAL_I100_FEEDBACK=ON` alongside `FOCUS_BUILD_PLUGIN=ON`. The feedback option defaults **OFF**. Its legacy off path is not qualified for the repaired combined-control behavior. The experimental VST3 controller bridge has format-specific synchronization and callbacks; the native bounded-operation guarantee does not apply to it. Focused recall tests do not qualify arbitrary concurrent state/control writers, coalesced sub-ULP histories or all DAWs.

Use the reviewed SDK build entry point, which adds `-fno-fast-math`, `-ffp-contract=off` and `-fdenormal-fp-math=ieee` without editing the SDK checkout. Desktop integration uses separately licensed JUCE 8.0.12. Its upstream VST3 source hash, reviewed generator hashes and generated-output hash gates remain mandatory; a matching version label is insufficient. Keep RTTI enabled. The two pinned helpers under `scripts/vst3/i100/` are preserved build inputs. Do not casually reformat them or weaken their gates. Generated JUCE implementation belongs only in the build tree, outside the upstream checkout.

## Change the interface without changing its contract

Generate the MPC skin with `python mpc-skin/scripts/build_onepage_skin.py --sdk /path/to/mpc-plugin-builder-sdk`. `build_mpc_skin.py` delegates to it. TUI JSON intentionally contains duplicate keys: do not round-trip it through a generic JSON serializer. Preserve all 387 ordered IDs, parameter bindings, Q-Link direction and touch bounds. Treat the purple profile and live displays as visualization; changing their drawing does not validate a DSP change.

### Native interface and artwork budget

The graph uses native scalar widgets: image-free version-3 `Meter` caps draw
the Priority line and instantaneous meter markers. `Slider` / `ColourBar`
draws the input spectrum; directly gated native rectangles draw output bars
and meter segments. Native `Plotter` requires a vector
provider; ordinary VST parameters cannot supply it. A prior prototype assumed
scalar Plotter behavior and failed on hardware despite its offline preview
passing. Do not restore that architecture. Threshold, Speed and Mix use
version-5 `Knob` / `GenericNoLabel`. Tilt and input/output gain use
native `Slider` / `TrackAndThumb` controls sharing one fixed 24×20 fader-cap
image. The native knob faces follow the MPC theme. The spectrum uses thin
4-pixel vertical bars on a 10-pixel pitch, preserving all 92 monitor bins per
display and leaving 6-pixel gaps. The grid uses one-pixel native background
rectangles; frequency/dB labels use native text. Static buttons, the page background, branding and the XY-pad
bullseye retain fixed artwork. A native alpha ramp gives spectrum bars a subtle
base-to-tip gradient and slightly shades the backdrop; the Priority profile
stays above it. No dynamic filmstrip or per-setting PNG is used.

Both spectrum traces use the same light three-band `[1, 2, 1]` visual average
in linear power across logarithmic frequency bins. The recipe in
`include/focus/spectrum_display.hpp` calls DSP Lab’s weighted-neighbor helper
on the UI worker. Raw FFT readings, audio and release decay remain unchanged;
above-Nyquist bins stay at the floor. Freeze holds the last published traces,
and Off clears them. No image is generated as levels change.

Meter tracks use native 1.5 dB lit segments with one-pixel gaps and an
instantaneous white level cap. Each segment binds directly to its level
threshold; warning colors no longer depend on oversized clipped ColourBars. The original blue/purple color covers levels below −6 dB;
yellow covers −6 to −3 dB, orange −3 to 0 dB, and red 0 to +6 dB. Both
stereo pairs use the same calibration. Segments precede the cap in paint order
and add no image assets.

ColourBar has a native two-pixel inset and minimum fill. The input fill is
padded inside clipped bounds. Each output bar instead uses 45 adjoining
4×2 native rectangles with directly bound range gates, for two-pixel vertical
steps and all 92 frequency bins. It has no full-height purple background,
inverse mask or glow. Both traces remain free of images and Path widgets.
`NonZero` changes a numeric value but does not invalidate zero; visibility
requires explicit `RangedEnabling` limits. Publication must bypass its 0.5 dB
update deadband when a bin reaches −72 dB, so live decay actually clears it.
The native graph background and grid paint first, then spectrum cores and
the Priority line. No masking or grid-restoration layers remain.
Keep monitors behind the XY pad/disabled shield and gain touch surface so
editable scalar sliders cannot write monitor parameters.

Each gain Slider, drag surface and readout binds directly to Parameter 384 or
0. Monitor controls bind to their own explicit IDs. Avoid identity `Data` maps
and nested monitor maps under gain controls. Static markings inherit a valid
parameter without value-dependent visibility gates.

Native `Focus` widgets indicate the parameter selected for the data wheel.
Draw Focus before editors: it receives pointer events, so a focus overlay placed
last blocks touch after selection. `acceptsHWFocus: No` does not make it
click-through. The misplaced circular Halo overlay is omitted from this build. The graph's
wheel target is Frequency; touching the separate Frequency or Priority gain
readout selects that scalar target. XY dragging still changes both axes.

Curve monitors remain IDs **15–198** with their existing display codec:
normalized **1/242 through 241/242** maps to physical −18 through +18 dB;
0/1 are hidden out-of-view sentinels. Meter-cap bounds compensate for that
reserved interval, with native pixel quantization. Do not change monitoring
ranges, saved-state formats or DSP to simplify drawing.

The conversion removes 25 dynamic PNGs, keeps 34 static PNGs byte-identical,
removes baked graph markings from the page background, and adds one tiny
shared fader cap. The following inventory counts one decoded RGBA8 copy per unique image:

| Artwork measure | Previous filmstrips | Native controls |
| --- | ---: | ---: |
| PNG files | 60 | 36 |
| Compressed PNG bytes | 1,507,957 | 46,113 |
| Decoded RGBA8 bytes | 46,615,296 | 3,749,632 |
| Decoded RGBA8 MiB | 44.46 | 3.58 |

This is a **91.96% reduction in the one-copy decoded-artwork estimate**, not a
measurement of MPC resident or GPU memory. Host sharing, component storage,
lazy loading and graphics copies affect actual RAM. Every retained PNG must
still stay below **16,384 pixels per side**; the native-control tests also
guard the small artwork budget.

The output rectangles add 4,140 native cell instances. Their geometry and
silence/level gates are checked locally, but their actual MPC RAM and redraw
cost still need hardware testing. The artwork estimate above does not include
these host-owned UI objects. Offline layout timings are not device timings.

### Spectrum buffer lifetime

Spectrum starts Off with no per-instance analysis allocation. Live creates
one fully initialized buffer generation on the UI worker: queue, history,
FFT workspaces, window, twiddles, bin tables and displayed levels. On the
local 64-bit build this is **1,246,704 heap bytes (1.19 MiB)**; the analyzer
object is **128 bytes**, plus one shared immutable 368-byte floor array.
Freeze retains that generation and its last traces. Off withdraws it, clears
the published monitor levels and frees it on the worker after any in-flight
capture finishes. The worker polls at approximately 33 ms. Turning Live on
again creates a fresh generation and waits for a new FFT window.

The bounded lease mechanism is DSP Lab's `rt_resource.hpp`; capture performs
no allocation, deletion, waiting or acquisition retry. Both worker and audio
must be quiescent before analyzer destruction. Allocation failure leaves the
display blank and retries on a later Live tick without affecting audio.
`focus_spectrum_memory_test` covers retirement, allocation failure, repeated
Off/On and an instrumented concurrent callback; the SDK-enabled publication
test covers the actual wrapper, Freeze and fresh Live analysis. Initialized
active analysis remains bit-exact; accepting capture before the first worker
activation is deliberately no longer supported.

Freeing the buffers returns them to the allocator; it does not guarantee an
immediate process-RSS drop. Host-owned UI components, static artwork and the
fixed ABI monitor parameters remain separate allocations. The shared helper
is supplied by the immutable DSP Lab revision in `requirements-dsp-lab.txt`.
Install that pin before configuring or building Focus; the packaged C++ headers
are compile-time dependencies and require no runtime DSP Lab installation on MPC.

Run the skin, native-focus and Priority geometry checks after generator or
layout changes. The preview uses DSP Lab's `ui_scalar_widgets.hpp` for cap and
fill geometry. It rejects scalar Plotter simulation. This remains an offline
layout approximation, not an MPC capture: focus dispatch, clipping, theme,
Freeze, save/reload and actual RAM/CPU require hardware acceptance. The earlier
failed native prototype does not qualify this replacement. Existing release
hardware verification applies only to 1.0.0.

With the optional JUCE preview target enabled, render the layout with:

```sh
cmake --build build-desktop --target FocusSkinPreview
build-desktop/FocusSkinPreview_artefacts/Release/FocusSkinPreview \
  'mpc/plugins/Focus DX/skins' 'mpc/plugins/Focus DX/build/params.json' \
  build-desktop/skin-preview --demo-meters --demo-spectrum
```

Configure that build with `FOCUS_BUILD_SKIN_PREVIEW=ON` as well as the desktop
options in the build guide. Omit both demo flags to use the default parameter
metadata. Demo levels are illustrative values in the renderer, not recorded
audio or a measurement of Focus processing.

## Test the layer you changed

Use the active environment for Python checks:

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
python -m unittest discover -s mpc-skin/tests -p 'test_*.py' -v
python scripts/check_no_audio.py
```

The [build guide](BUILD.md) gives the CMake/CTest commands. Core tests cover dynamics and shared-control rules. With the external SDK, native tests exercise actual parameter conversion, state recall, stale feedback, forced interleaving and notifications. `validate_mpc_host.py` excludes only named volatile monitor readings from state equality; persistent settings remain checked. Never write monitor values or broaden exclusions to manufacture equality.

Use actual native/VST3 audio checks for adapter changes, preserving exposed physical values, event order, rate, block pattern, reset and original sample positions. Keep original-request residuals. The historical 13-parameter Quick Match tools cannot replace the 387-parameter wrapper checks. Archived Standard tests require separately frozen 0.4.2 headers, never current Live headers. Run relevant sanitizer/concurrency checks for ownership changes and both ARM builds for native changes. Mac-hosted timing is not MPC CPU or hardware verification.

Legacy comparison scripts retain Standard-IDX component, preroll and fitting
defaults. Inspect them before reuse: a default run is not the current Live
acceptance protocol. `fit_spectral_bank.py` uses the small historical tone
datasets in `tests/fixtures/standard-idx/`; its fitted bank is an earlier model,
not current Live calibration.

## Keep audio temporary and results reproducible

Synthesize, process and score one short case at a time through DSP Lab. Do not materialize a full generated corpus. For tests requiring files, the compatibility entry point delegates cleanup to DSP Lab:

```sh
python scripts/audio_test.py -- /absolute/path/to/test --output '{audio_dir}/render.wav'
```

The working directory and temporary-directory variables point to an owned scratch directory. Use absolute executable/input paths. Cleanup runs after success, failure or graceful termination before the next case. Caller-owned inputs and reference recordings are never deleted. Store durable scalar JSON outside scratch; audio and dense sample arrays stay out of Git. Explicit manual export with `compare.py generate --probe NAME` is separate from ordinary tests.

Record source/tool pins, settings, input/reference/binary hashes, sample rate, blocks, reset and latency policy. Distinguish fresh reference captures from cached replays and cross-format parity from reference equality. DSP Lab's generic metrics do not replace Focus's historical fitting objective or its acceptance gates. Keep rejected results and original provenance. Finite numerical matches do not establish universal or audible identity; consult [Validation](VALIDATION.md) before describing a build's status.

Keep raw run ledgers under ignored `measurements/`; publish compact reviewed
summaries in `docs/validation/`. Use absolute report paths outside the scratch
directory when a test runs through the temporary-audio wrapper.

## Working with an assistant

The versioned [Focus DX skill](../skills/focus-dx/SKILL.md) covers usage, build/install work and comparison objectives. It applies the same DSP Lab boundary as this guide and can be installed as `$focus-dx` in Codex.
Copy `skills/focus-dx` into `~/.codex/skills/` (or the configured Codex skills
directory) to make it available to future chats.

## Updating the comparison figure

The README figure presents the scalar results in `docs/validation/summary.json`.
After qualifying new results, regenerate its Focus-specific layout with:

```sh
python -m pip install -r scripts/requirements-visuals.txt
python scripts/render_validation_chart.py
```

This script only presents existing results. It performs no capture, scoring or
acceptance decision. Reusable experiment components belong in DSP Lab as above.

## Reusable runtime DSP

See [runtime integration](RUNTIME_DSP.md) for shared blocks, per-plugin settings, build dependencies and the exact-output regression command. Prefer parameterized shared mechanisms before adding local copies. Sound-specific design and acceptance remain in this plugin.

## CPU and idle processing

[Performance](PERFORMANCE.md) describes paired coefficient arithmetic, exact zero-input suspension, meter delivery, FFT mode guarantees and reproducible before/after checks. Preserve the full audio/observer oracle and measure actual MPC deadlines separately.
