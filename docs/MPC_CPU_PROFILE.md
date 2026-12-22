# Measure Focus DX CPU on an MPC

This is a diagnostic preview, not a release. It retains the normal Focus DX UI,
UID, parameter order, state and zero reported latency. Timing calls add CPU work;
these packages are for measurement in a saved test project. No audio is recorded.

Two packages provide the same instrumentation:

- `focus-dx-baseline-d865-cpu-profile-mpc.zip`: current-main DSP/meter behavior.
- `focus-dx-optimized-03dc-cpu-profile-mpc.zip`: proposed CPU optimizations.

They have the same plugin identity and folder. Install **one at a time** using
[the installation guide](INSTALL.md). Export reports before replacing a package.
Save your project before an app restart. Creating these ZIPs does not install them.

## A repeatable test

Use a disposable saved project, one instance and the same music, sample rate,
volume, controls and background activity for each package. Turn off other effects
where practical. Keep each condition steady for at least 30 seconds and note its
time. The default is Spectrum Off. Try these conditions with both packages:

| Condition | What it reveals |
| --- | --- |
| Off, playing music, Threshold 0 | Neutral processing and wrapper work |
| Off, Threshold −24 then −48 | Active spectral processing without display FFT |
| Off, Priority Bell/shelves, gain/frequency and Tilt sweeps | Control/coefficient-update cost |
| Live, same settings | Additional capture/analyzer/publication cost |
| Freeze, same settings | Held display; no new FFT or capture |
| Off, bypass | Bypass and maintained state/control work |
| Off, stop input; wait for tails | Settling and idle cost |
| Repeat with edit screen closed | Host UI/render contribution |

Take a separate uninstrumented MPC meter reading if you want an end-user check
of instrumentation overhead. Do not compare different music passages or assume
Mac timing predicts MPC CPU. An instrumented baseline/optimized A/B uses the
same clock recipe, but overhead can still perturb scheduling.

## Get the measurements

The worker writes JSON under the installed plugin's `Content/CPU Profiles`.
Use the SDK's plugin-folder export/backup workflow or copy that directory from
the USB/network share. Stop playback and remove the test instance (or close the
disposable project) to flush its final summary **before exporting**. Closing the
edit screen alone does not unload the plugin. Export I/O during playback would
contaminate the test. Keep `Content/CPU-PROFILE-BUILD.json` with the reports.

Each instance retains one cumulative summary and 64 rotating five-second window
files (roughly the last 5m20s); reporting is approximate and follows worker
scheduling. Each new instance creates another session. Old sessions are not
automatically deleted. After exporting, remove unwanted old reports while the
plugin is unloaded. No generated audio or dynamically changing images are used.

For a folder-copy ZIP export, collect reports on your computer:

```sh
python scripts/collect_cpu_profile.py --zip /path/to/export.zip \
  --output /path/to/cpu-measurements.json
```

The default ZIP prefix is `FreqHeads - VST - Focus DX/Content/CPU Profiles`.
Use `--prefix` if your export contains a different enclosing directory. Collection
reads JSON without extracting the ZIP or loading any plugins. It retains raw
reports and hashes; it does not fit corrections or merge sessions.

## Read the results

- `audio_callback.cpu_percent_audio_budget`: Focus callback thread CPU divided
  by the delivered frames' audio duration. 10% means one tenth of **one audio
  core's deadline budget**, not 10% of the entire MPC. Variable blocks are weighted.
- `dsp_core`: nested `Dynamics::process` cost. Callback minus core can help locate
  wrapper overhead; do not sum these overlapping rows.
- `wall_percent_audio_budget`, peak times and `wall_deadline_overruns`: elapsed
  callback time, including scheduling stalls. CPU-budget overruns count work
  exceeding the same deadline. They are different symptoms.
- `ui_worker` includes analyzer/publication work; `analyzer_update` is nested
  within it. `profiler_service` separately records aggregation/report overhead.
- `process_cpu_percent_one_core_over_interval`: the **entire MPC host process**,
  including other plugins and UI. It can exceed 100%; it is not Focus-only CPU.
- External `fft_transforms`, `captured_frames`, and their window deltas show
  whether analyzer work stops in Off/Freeze. The counters are cumulative across
  spectrum toggles; compare deltas. The analyzer's old pending work may be
  discarded at a mode transition. Steady Off/Freeze should add none.
- Context rows separate Spectrum, Bypass, exact-zero input and delivered-control
  changes. Settings are the **last delivered settings in that bucket**, not a
  complete automation trace. Inspect steady windows for reliable comparisons.

Null CPU values mean the OS clock is unavailable. Nonzero dropped records,
clock failures or report errors must be investigated; incomplete samples do not
qualify a performance claim. A window is assigned when its records are drained.
The summary covers the session and may combine different tests.

## Measurement cost and boundaries

Full callback instrumentation reads wall/thread clocks eight times. Raw values
include clock overhead; none is subtracted. Empty-scope calibration is measured
on the worker and reported as context, not an audio-thread correction. Callback
spans exclude final queue publication and the final CPU-clock-read tail.

The profile session preallocates a fixed queue/statistics block; `queue_bytes`
and `session_bytes` report its exact size for the target ABI. Worker JSON/file
operations add temporary memory; those allocations and host render/cache memory
are not included in that size. There is no allocation, free, application lock,
file write or retry loop in the audio profiling hooks. OS clock calls still make
this unsuitable as a hard-real-time production instrumentation promise.

Reports are written only on the worker, without fsync. The current reporting
cost appears in the following snapshot; the final self-report tail is excluded.
A read-only plugin folder prevents reports, but must not stop audio. This build
measures CPU; it does not demonstrate new sonic parity or hardware qualification.

## Build from source

Use the prerequisites in [Build](BUILD.md), including the pinned DSP Lab package:

```sh
python scripts/build_mpc.py --sdk /path/to/mpc-plugin-builder-sdk \
  --cpu-profile --cpu-profile-tag optimized-03dc
python /path/to/mpc-plugin-builder-sdk/tools/package.py 'mpc/plugins/Focus DX'
```

Without `--cpu-profile`, every instrumentation hook is compiled out. For local
host tests, set `MPC_PLUGIN_FOLDER` to an owned scratch directory containing
`Content` so reports cannot be written into source or an installed plugin.

## Compare release optimization on the device

The SDK normally uses `-O2`. An optional `--optimization O3` applies `-O3` after
SDK flag assembly, retaining the reviewed floating-point flags. Without this
option the existing default remains. SDK `--debug` still selects its normal
unoptimized debug build. The package records the request and SDK build-script
hash; use `--verbose` for exact compiler commands.

```sh
python scripts/build_mpc.py --sdk /path/to/mpc-plugin-builder-sdk \
  --cpu-profile --cpu-profile-tag optimized-o3 --optimization O3 --verbose
```

This is a compiler-policy experiment with the same DSP and UI. Local timings
are not MPC savings. Compare the same music loop/settings after warmup, retain
both O2/O3 reports and export only after playback stops. O3 must not be called a
fix for the reported high load until the target comparison supports it.
