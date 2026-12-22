# Focus DX and shared runtime DSP

Focus DX composes the header-only [DSP Lab runtime API](https://github.com/freqheads/dsp-lab/blob/e7ed8b6bdfff04e5ea280a23a2f020f4bece1d47/docs/RUNTIME_DSP.md).
This extraction shares processing mechanisms while retaining this plugin's sound-specific design, parameter/state contracts and signal-chain timing.

| Usage | Shared configuration | Local behavior retained |
| --- | --- | --- |
| Analyzer FFT | Shared butterflies, forward transform, local pre-permuted input/twiddles | UI worker scheduling, stereo packing, normalization and bin/display policies remain local. |
| Live shelves | `biquadValue` with grouped double arithmetic | Preserve existing root/coefficient design, normalization, histories and shelf topology. |
| Gain controls | Float decay smoothing and `reciprocalControl` | Band detector, frequency weighting, knee/floor and attack/release coefficient design remain local. |
| Archived Standard limiter | Compatibility alias to `PeakLimiter<>` with historical defaults | Remains disconnected from the Live engine; current zero latency is unchanged. |

## Build dependency

Install `requirements-dsp-lab.txt` with the Python used by the build before compiling. The pin selects immutable shared source; no sibling-checkout include fallback or copied shared headers are used. Native binaries embed the code and need no Python/DSP Lab installation on a DAW or MPC. Rebuild after upgrading the pin. Retain the existing floating-point flags and denormal behavior.

For CMake consumers, `DSPLab::runtime` works through the installed Python package or an explicit native `DSPLab_DIR`. SDK build entry points obtain the same include directory from DSP Lab. Direct compiler invocations must add `-I` followed by the directory from `dsp_lab.cpp.get_include()`. Virion Make users may instead set `DSP_LAB_INCLUDE` for a Python-free native header installation.

## Regression objective

The objective is unchanged output from the pre-extraction version on the same platform and compiler recipe. It is not a new match claim against a commercial reference plugin. The frozen source commit, settings and procedural signal recipe are in `tests/runtime_reuse.py` and `tests/runtime_reuse_probe.cpp`.

```sh
python tests/runtime_reuse.py --output build/runtime-reuse.json
```

The adapter calls DSP Lab's generic immutable-source comparison API. It exports only tracked source from the specified locally available Git commit, compiles the same probe against baseline and working headers, compares the unmodified result stream byte for byte, retains hashes/commands/compiler identity and removes temporary audio/binaries. It never normalizes, aligns or fits gain. A mismatch fails the command. Keep the baseline commit available locally (fetch it explicitly when using a shallow checkout).

The declared cohort includes 8/44.1/48/96/192 kHz, automation, reset and tails. Callback sizes are 1, 37, 128 and 511 frames, compared at the same schedule. Focus additionally checks spectrum-analyzer levels and the archived limiter. This cohort does not establish universal cross-compiler/ARM output equivalence or replace real host/device and listening validation.

## Extending this integration

Prefer the same block with explicit numeric arguments or compile-time policies when a new usage shares its mechanism. Keep distinct filter topologies, transfer laws and sound-specific coefficient design distinct. Document any new selection here and in DSP Lab's runtime API, add relevant behavior checks, and rerun this oracle plus the existing plugin/wrapper tests. Preserve state IDs, reset/warmup, precision/FMA/grouping, update clocks, approximation functions, stereo linking and latency.

The default probe recipe uses the plugin's contraction setting: explicit off
for FATSTACK/Focus, compiler default for Virion/VoxShift. Use
`--fp-contract off` and `--fp-contract on` to check both modes. Delta smoothing
retains the original single expression so compiler-permitted fusion remains
possible; explicitly fused decay and separately rounded gain/filter kernels
retain their distinct policies.

Recorded local results and scope: [runtime-reuse.json](validation/runtime-reuse.json).

## CPU optimization integration

The additional `DoublePair` helper evaluates two independent shelf coefficient
lanes while retaining the local design equations and grouping. Existing scalar
audio kernels remain unchanged. `ExactZeroInputCache` certifies an analysis-bank
positive-zero fixed point from a byte comparison of all edge state; Focus owns
the periodic check and invalidates the certificate on nonzero input/reset.
Neither helper allocates, waits or adds latency. This is not amplitude-based
silence gating or unconditional bypass suspension. See [Performance](PERFORMANCE.md)
for scope, meter policy, rejected trials and the extra same-position audio tests.

## Callback-local block analysis

The fixed analysis crossover bank uses DSP Lab's `biquadDf1DelayedLastBlock<T>`
with `DoublePair` and held section coefficients. Focus owns the 15 crossovers,
four stages, 32-sample tile size, original scalar idle/overlap route and clock
policy. The kernel adds no allocation or audio buffering latency. Both matching
formats use this same core; host/control delivery remains adapter-specific.
See [performance and preservation checks](PERFORMANCE.md#callback-local-analysis-batching).

The current dependency is pinned to DSP Lab `b521020c69898587edcaad3a170c761c03cb8c38`. The [block API contract](https://github.com/freqheads/dsp-lab/blob/b521020c69898587edcaad3a170c761c03cb8c38/docs/CALLBACK_BLOCK_FILTERS.md) documents arithmetic and ownership.

Callback tiling is qualified for Clang. Other compilers retain the original scalar loop; the GCC contraction-on parity gate caught a rounding difference and remains enabled.


## Optional CPU arithmetic policies

The immutable DSP Lab pin in `requirements-dsp-lab.txt` now includes
`quantizePositiveFloat`, `ReflectedMappedDC`, `biquadFusedTdf2` and
`pruneTinyState`, documented in its runtime API. Focus selects them only under
`FOCUS_APPROXIMATE_CPU=1`. Gain quantization uses Drop7/nearest at or above the 1 kHz
crossover boundary; AArch64 analysis uses explicit binary64 FMA and a 1e-16
history-pruning threshold at the existing checkpoint. Histories and idle
certificates remain exclusively audio-owned. There are no new process
allocations, locks, queues or latency stages in these kernels.

The normal profile continues to use the exact extraction/batching regressions.
The optional profile intentionally uses separate approximation tests and
reported strict failures; do not substitute its bounded-error pass for exact
runtime reuse. Both formats must compile with the same profile. See
[performance and latency](PERFORMANCE.md#opt-in-approximate-cpu-profile).
