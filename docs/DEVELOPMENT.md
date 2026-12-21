# Developing Focus DX

This guide covers the unreleased Focus DX 1.1.0 source. Use the [build guide](BUILD.md) for compiler, SDK, packaging and installation prerequisites. [Validation](VALIDATION.md) separates current evidence from remaining limits; [Experiment history](EXPERIMENTS.md) explains objectives and historical results. Plugin users do not need the experiment tools to install the released MPC package.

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

## One engine, explicit adapter responsibilities

`include/focus/dynamics.hpp` supplies `focus::Dynamics` to both formats. Shared codecs and `control_delivery.hpp` preserve the order and history of requested controls. The MPC SDK adapter is `mpc/plugins/Focus DX/src/FocusDynamics.cpp`; the JUCE desktop adapter is `plugin/processor.cpp`. Input trim, native UI publication and host notifications remain adapter responsibilities.

The H007 codec in `include/focus/history_native.hpp` retains Priority, Tilt and Mix history. A public normalized knob value and the value delivered to DSP are not always interchangeable: conversion order, rounding and suppressed updates matter. Preserve those distinctions rather than reconstructing every history from the latest visible value.

Frequency delivery likewise separates the requested value for the current audio block from feedback that may affect a later block. Both matching adapters use the shared model; their host queues, parameter conversions and notification bridges still differ. Changing these paths requires adapter tests, not only a bare-core render. Add no compensating audio delay to hide a control-delivery error. Reported buffering latency and frequency-dependent filter timing are separate measurements.

## Preserve native identity and state

Keep manufacturer `FreqHeads`, UID `FQsg`, all **387 ordered native parameter IDs**, four programs and the **15-field control-state contract**. This includes 14 retained settings and Quick Match, a momentary action that saves cleared. The other 372 fields publish meters, curve and spectrum values.

The ordinary version-2 native state envelope is **8,944 bytes**. Existing Output-authority and H007 extensions can make it longer. Validate the supported schema before restoring; preserve extensions and exact persisted tags. The codecs in `include/focus/` define accepted full and partial state forms.

State/program loads require quiescent lifecycle boundaries. They recall controls and existing Priority/Tilt/Mix state, then initialize the new frequency-delivery history from recalled controls. This is functional recall, not uninterrupted private-history continuation or compatibility with another product's saved state. Partial loads that omit Frequency preserve its committed value; invalid program IDs are no-ops. Keep the desktop state tags and existing `FOCUS_*` configuration names stable too.

## Respect thread and build boundaries

The native control path supports one serialized, non-reentrant external writer. Unsupported overlapping actors are rejected. Audio acquisition uses bounded operations and retains a previous coherent image when acquisition conflicts; it does not wait for the writer. The added acquisition path introduces no host calls, SDK setters, locks or retry loops. Non-audio save snapshots may retry and can starve during continuous edits. UI notifications run through the existing worker, which joins before destruction.

For the matching desktop path, enable `FOCUS_EXPERIMENTAL_I100_FEEDBACK=ON` alongside `FOCUS_BUILD_PLUGIN=ON`. The feedback option defaults **OFF**. Its legacy off path is not qualified for the repaired combined-control behavior. The experimental VST3 controller bridge has format-specific synchronization and callbacks; the native bounded-operation guarantee does not apply to it. Focused recall tests do not qualify arbitrary concurrent state/control writers, coalesced sub-ULP histories or all DAWs.

Use the reviewed SDK build entry point, which adds `-fno-fast-math`, `-ffp-contract=off` and `-fdenormal-fp-math=ieee` without editing the SDK checkout. Desktop integration uses separately licensed JUCE 8.0.12. Its upstream VST3 source hash, reviewed generator hashes and generated-output hash gates remain mandatory; a matching version label is insufficient. Keep RTTI enabled. The two pinned helpers under `scripts/vst3/i100/` are preserved build inputs. Do not casually reformat them or weaken their gates. Generated JUCE implementation belongs only in the build tree, outside the upstream checkout.

## Change the interface without changing its contract

Generate MPC artwork with `mpc-skin/scripts/build_onepage_skin.py --sdk /path/to/mpc-plugin-builder-sdk`. `build_mpc_skin.py` delegates to it. TUI JSON intentionally contains duplicate keys: do not round-trip it through a generic JSON serializer. Preserve parameter bindings, Q-Link direction and touch behavior.

Every shipped PNG dimension must be strictly below **16,384 pixels**. Spatial tiles reconstruct the original filmstrip frames without scaling; gain faders retain one continuous drag surface across tiles. Run the skin, tile and Priority geometry checks after generator or layout changes. Treat the purple profile and live displays as visualization; changing a drawing does not validate a DSP change.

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
