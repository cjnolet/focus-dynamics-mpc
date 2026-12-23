# CPU use and performance checks

Focus DX 1.2.0 MPC downloads use the optimized CPU profile below. The standard
profile remains the default for source builds. The dynamics engine continues
to run when Spectrum is Off: the analyzer and the compressor are separate work.

## Spectrum modes

- **Live:** capture input and post-effect output and run FFTs on the worker.
- **Freeze:** stop capture and FFT scheduling; retain the last traces and buffers.
- **Off:** stop capture and FFT scheduling, clear the traces, and reclaim analysis
  buffers after any in-flight capture releases them.

An operation already in progress can finish at a mode transition. Subsequent
Off/Freeze worker ticks run no FFTs. Returning to Live starts a fresh analysis
window. The actual native-wrapper test checks transform and captured-frame
counters, not just whether the picture changes. These choices do not alter audio.

## Optimizations in this source

Independent shelf coefficient calculations use DSP Lab's two-double arithmetic
lanes. The root/coefficient design, normalization, precision, per-sample update
cadence and per-channel filter order stay unchanged. The analysis crossover's
small processing method is inlined to remove call overhead.

The analysis bank can suspend repeated positive-zero input steps only after a
trial transition leaves **all recurrence state bytes unchanged**. It reuses that
exact output while retaining the state, and resumes ordinary processing on the
next nonzero input. State and coefficient resets invalidate the certificate.
Checks are bounded at block boundaries; they allocate nothing. There is no
silence threshold, tail reset, gain fitting or added latency.

This does **not** suspend an entire bypassed plugin carrying audio. Detectors and
filter histories remain active where a shortcut could change the return from
Bypass. Quiet tails that still evolve also remain active. The fast path is a
conservative fixed-point optimization, not an approximate sleep mode.

Native input/output meter notifications run at approximately 15 Hz, independently
of the 30 Hz control/curve/spectrum worker. Only lanes that change by 0.25 dB,
cross a warning-color boundary, or reach the exact silence floor notify the
host. Actual meter monitor values and audio keep their existing cadence. This
reduces redundant automation/display requests during stable audio and silence.
The native skin API supplies no reliable editor-visibility signal; this code
does not guess whether the screen is open.

## Evidence and limits

Local Mac process timings rank candidates; they do not measure MPC CPU percent
or worst-case callback deadlines. The fixed workload, full measurements,
compiler and source hashes belong in the validation report. A checksum used by
a timing recipe is separate from the full audio/observer equality tests.

Two initial trials were rejected: rearranging scalar stereo-filter calls did
not improve timing, and an additional coefficient-root cache did not demonstrate
an incremental benefit. Neither is enabled in the accepted source. Existing
last-gain and phase caches remain in use.

## Reproduce the software checks

Install `requirements-dsp-lab.txt` with the build Python. From the repository root:

```sh
python tests/cpu_preservation.py --output build/cpu-preservation.json
python tests/cpu_preservation.py --fp-contract on --output build/cpu-preservation-other-fp.json
python tests/runtime_reuse.py --output build/runtime-reuse.json
```

The CPU preservation probe compares against the installed pre-optimization
commit at the original sample positions, without gain or alignment fitting.
It includes fresh silence, signal/tails/resume, Bypass transitions, parameter
combinations, microscopic signals, reset and observer state. DSP Lab generates,
compares and removes one rate/block case at a time. Source/metric summaries stay;
transient dense output does not.

`tests/performance_probe.cpp` supplies a finite in-memory timing workload:
arguments are mode (`0` neutral, `1` active, `2` Bypass, `3` fresh silence) and
block count. Use DSP Lab's `cpp.benchmark_programs` with isolated reference and
candidate include trees, serial alternating run order and warmups. Preserve the
production floating-point flags. Do not benchmark alongside builds or other
experiments, and verify the result stream and full audio tests independently.

Run the native/ARM builds and actual host checks from [BUILD.md](BUILD.md).
Device CPU, UI responsiveness and listening remain separate hardware tests.

### Retained baseline limitation

The longer 8 kHz stress recipe aborts the immutable pre-optimization baseline's
finite-value guard during its active-signal phase, before candidate execution.
It is retained as a failed baseline diagnostic, rather than counted as a
passing optimization comparison. The expanded CPU acceptance cases use
44.1/48/96/192 kHz with the same signal/control recipe. The existing shorter
8 kHz runtime-reuse cohort remains a separate check; neither result provides
new long-run 8 kHz qualification.

The [validation summary](validation/cpu-optimization.json) retains all measured timing pairs, software checks, source hashes and the failed low-rate baseline diagnostic.

Inspection of the Cortex-A55 ARM64 output confirms paired-double and four-float NEON arithmetic. The baseline already contains SIMD; added vector instructions do not quantify how much DSP time is parallel or predict whole-plugin speedup.

## Measure on the MPC

The optional [standalone CPU profiler](MPC_CPU_PROFILE.md) records callback/core
thread CPU and wall time, worker/analyzer work, deadline overruns and FFT/capture
counts. It includes a matching baseline build recipe, bounded per-session reports
and explicit clock overhead. Hardware results remain pending until measured.

## MPC profiling at deep Threshold

The first instrumented MPC XL session shows the DSP core rising from about
2.9% to 11.4% of one audio core's frame budget in selected neutral/deep-compression
windows with Spectrum frozen. Those passages were not controlled identical A/B
replays, and these percentages are not the MPC global meter. No deadline
overruns were recorded in those windows. Closing the editor did not materially
change the user's reported meter reading. The installed ARM64 module already
contains two-lane double and four-lane float NEON arithmetic.

Repeated shelf coefficient generation is a target for further measurement;
the profile did not count individual coefficient redesigns. Several local
inlining, SIMD-reordering and numerical-angle trials showed no convincing
improvement and are not enabled. See [the investigation summary](validation/cpu-hotspots.json).

An optional [O3 profiling build](MPC_CPU_PROFILE.md#compare-release-optimization-on-the-device)
keeps the exact DSP source and strict floating-point flags. Twelve local full
audio/observer streams are byte-identical between O2 and O3. Reported-control
synthetic workloads showed about 3–5% less local process wall time; this is not
a prediction or acceptance result for the MPC. The SDK default remains O2.

For the reported-control synthetic timing recipe, compile
`tests/performance_reported_controls.cpp` through DSP Lab's
`cpp.benchmark_programs`: mode 1, 10,000 blocks and Speed argument 10 or 1 ms.
Use identical includes and strict math flags, with reference `-O2` and explicit
`candidate_flags` selecting `-O3`. Keep its serial alternating pairs and warmup.
This is generated audio in memory and does not replay the MPC music passage.

## Callback-local analysis batching

The audio engine now processes the fixed IIR analysis bank in tiles of up to
32 samples within the current callback, using DSP Lab's delayed-last DF1 block
kernel and existing independent double lanes. Certified idle callbacks and
offset-overlapping channel buffers retain the original scalar sample loop.
This preserves the 16 bands, per-sample control/coefficient updates, histories,
state, and zero added buffering latency. It does not add audio worker threads.

Twenty investigations led to this candidate. Local Mac process wall time fell
6.8–7.5% on three active core workloads and 6.4% in the controlled native-adapter
workload. Neutral processing improved 11.9%; silence showed no regression.
The native-adapter timing stops the background worker and advances display
publication deterministically. These figures are not measured MPC CPU savings.
Code size grows about 1.2% on ARM32 and 1.5% on ARM64; device CPU, stack and
deadline behavior still require hardware testing. The [summary](validation/cpu20.json)
retains the other outcomes, including regressions and rejected NaN handling.

To compare complete audio/control/observer streams against the installed-preview
source with no gain or delay fit:

```sh
git fetch --no-tags --depth=1 origin f3a245b90fb8cdc9d8404067dffed02d28a3ab65
python tests/cpu_batch_preservation.py --full --output build/cpu-batch-preservation.json
```

The recipe covers 44.1/48/96/192 kHz and 1/37/128/511-frame callbacks, control
automation, Priority shapes/frequency/gain, Tilt, both knees, bypass, Mix,
Quick Match, exact Output targets, reset/tails and invalid input containment.
`--optimization O2` checks the SDK's unchanged default optimization policy.
Generated streams and compiler products are cleaned case by case through DSP Lab.

The tiled schedule is enabled for Clang, including the MPC SDK's Zig/Clang
builds and the tested Apple compiler. GCC keeps the original scalar sample
loop: Linux CI found that its contraction-on policy changed output under the
tiled schedule. The original failing run is retained; both existing parity
gates remain unchanged. This compiler qualification preserves the prior
GCC behavior rather than claiming a portable speedup.


## Opt-in approximate CPU profile

The 100-agent study produced an optional profile, enabled with
`FOCUS_APPROXIMATE_CPU=ON` in CMake or `--approximate-cpu` in the MPC build
entry point. It defaults **OFF**. This is a compile-time choice shared by native
and VST3 DSP, with no new user parameters or preset/state fields.

The profile uses prepared reflected coefficient normalization, the existing
exact-angle cache, nearest gain quantization dropping seven binary32 mantissa
bits only at or above the 1 kHz crossover boundary, and AArch64 fused two-state
analysis sections. At the existing checkpoint it prunes finite nonzero analysis
histories smaller than 1e-16, invalidates the idle certificate on a change,
and proves a fixed point before suspending further positive-zero processing.
Other architectures retain their original analysis recurrence. Shared arithmetic
is maintained in DSP Lab; Focus owns crossover eligibility and topology.

On Mac ARM64, the qualified candidate took **12.28–19.37% less elapsed time**
in four repeated real-music native-wrapper workloads, **58.51% less** in the
specified music-to-silence workload, and **12.26% / 35.96% less** in the active /
neutral procedural native workload. These are serial host process timings with
startup/teardown included, Spectrum Off and deterministic worker opportunities;
they are not MPC CPU percentages or worst-case deadline measurements. The core
object remains 75,696 bytes on that host; this is not whole-plugin RSS.

All 44 frozen core cases/132 windows and the final 32-case direct IDX Live
recheck/288 stereo-MID-SIDE windows pass the separately declared approximation
limits. The reference recheck uses four excerpts totaling 18 unique seconds at
44.1 kHz; it is a reused holdout cohort. **15 core windows and 33 reference tail
projection windows still fail the original strict exactness gate.** No failure
is waived, and there is no blind-listening or MPC CPU acceptance claim.
The earlier coarser gain quantization failed a tail and was rejected.

The exact integration native/VST3 builds reproduce all 32 qualified candidate
outputs. Both ARM variants compile, and all 32 SDK-enabled local tests pass.
Default builds retain their exact-output regression coverage. See the compact
[study records and all 100 outcomes](validation/cpu100.json).

Faust's tested earlier analysis adapter was slower and is not selected.
Signalsmith remains a separate promising display-worker option; its earlier
20–23% local FFT-worker savings do not reduce Spectrum Off audio work.
Neither dependency is required by this profile.

## Measured signal latency

The integration was checked through the actual native plugin, actual VST3 and
core C API: **84 tests per format, 252 total** at 44.1/48/96/192 kHz and
37/128/511-frame callbacks. Neutral, Bypass, conditioned compression, low Bell,
Low Shelf, High Shelf and hot mixed-output profiles all reported **zero samples**
of plugin latency and showed **zero samples of causal onset delay**. Neutral
and bypass impulse peaks remain at the input event. Active tests explicitly
include one second of carrier before a side impulse; no part is hidden or
aligned away. Changing callback partitions is not universally bit-exact in
this approximate profile; that remains separate from onset latency.

These results exclude added plugin buffering/lookahead. Frequency-dependent
IIR phase response is not treated as a delay to remove or copy. The MPC's total
analog/digital input-to-output latency, including host/audio-device buffers,
has **not** been measured by this software test.

Reproduce the core/VST3 timing probes on a local source build:

```sh
python scripts/measure_latency.py \
  --core build-approx/libfocus_automation_core.dylib \
  --plugin 'build-approx/FocusDynamics_artefacts/Release/VST3/Focus DX.vst3' \
  --blocks 37 128 511 \
  --profiles neutral bypass active_side active_bell_low active_low_shelf active_high_shelf active_mix \
  --report build-approx/latency.json
```

Build the C API with `FOCUS_BUILD_AUTOMATION_TOOLS=ON`; use `.so` instead of
`.dylib` on Linux. The native ABI measurement uses the existing Focus-specific
public host adapter; it is separate from a physical MPC round-trip test.
