# CPU use and performance checks

Focus DX 1.1.0 is an unreleased source build. Its dynamics engine continues to
run when Spectrum is Off: the analyzer and the compressor are separate work.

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
