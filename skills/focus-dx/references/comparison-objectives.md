# Comparison objectives

The target is **Waves IDX Live stereo**, with Focus remaining a low-latency
processor. Verify the installed component name/version and latency. In the
recorded host it is `IDX LIVE Intelligent Dynamics Stereo`; standard IDX is a
different target with historical capture-latency and model assumptions.

Inspect legacy script defaults before reuse. `tools/compare.py`,
`capture_priority_grid.py` and older reference tools retain historical Standard
component, preroll or fitting-objective choices. Their default invocation is not
the current Live acceptance protocol.

Read current `docs/VALIDATION.md`, `docs/validation/summary.json` and
`docs/EXPERIMENTS.md`. Verify the baseline source/artifact identity rather than
assuming every current build reproduces a previous acceptance record.

## Define a fair experiment

Match physical user settings through each host's public interface; different
normalized spaces and float precision make raw normalized-value copying unsafe.
Record requests, setter order, actual readbacks, effective history, sample rate,
callback partitions, reset/load/prepare behavior and exact source/tool/binary pins.
Keep reference binaries and licensing unchanged.

Use DSP Lab for reusable signal, host, I/O, metric, provenance and case-lifecycle
components. Keep the Focus parameter recipes and acceptance gates in this repo.
Check the pinned APIs rather than inventing local substitutes. New reusable
infrastructure goes upstream to DSP Lab before a reviewed Focus pin update.

For music studies, select sources reproducibly from the authorized readable
pool, preserve seed/eligibility/exclusions, and copy chosen originals locally
before decoding. Use WAVs for the current workflow unless the requested cohort
changes. Retain originals, decoded hashes and small reference evidence sets.
A sampled/incomplete inventory is not a census or a full-length mix benchmark.

## Exercise interactions, not just isolated knobs

Prioritize the largest measured residuals and include holdouts. Cover joint
Priority Frequency/gain, Bell/Low-Shelf/High-Shelf, Priority Off and independent
Tilt; include low-frequency corners, extreme gains and changes across blocks.
Combine those with Threshold, Speed, Knee, Auto Gain, Output, Mix, hot inputs,
Bypass and actual Quick Match actions. Check both audio and saved-control recall.

Control history matters. Current requested Frequency is frozen before feedback
that can become a later input. Preserve physical setter order and callback
positions. Include variable low-frequency histories and declared block sizes,
then test the actual native and VST3 wrappers. A static response, core-only match,
shared knob names or native↔desktop match alone is insufficient reference evidence.

## Scoring contract

The documented acceptance protocol compares original sample positions with
**no alignment, gain fitting, normalization, resampling, preroll or omission of
clipped samples**. Measure plugin/host latency separately; do not turn an offset
or a filter's phase response into an added audio delay. Protocol changes require
a separately declared experiment, not a retrospective correction of failures.

For the strict waveform gate, require **both** relative RMS error <= `1e-4` and
peak error <= `1e-4` FS. Use DSP Lab primitives for the calculation and preserve
Focus's documented objective: float64 energy sums without a denominator floor;
zero reference/zero error gives zero, while nonzero error against zero reference
energy fails the relative gate. Retain float32 byte equality separately.

Score music, MID/SIDE, complete output and a one-second silent tail separately.
Retain subnormal differences rather than flushing them before scoring. Preserve
strict prior passes and clipping protections; freeze study-specific material
regression guards before tuning. Better averages do not waive protected failures.

Keep development fits, fresh reference/holdout captures, accepted-output replays,
format parity, state/concurrency checks and listening tests distinct. If an
observer fails, inspect its source-defined state/framing assumptions before
calling it an audio defect; preserve the failed attempt and qualify any corrected
observer separately.

## Report what the evidence proves

The documented checkpoint contains **648 fresh reference comparisons plus 944
accepted-output replays**, not 1,592 fresh captures. Final rebuilt native and
matching VST3 artifacts each reproduce 1,592 complete qualified outputs. Fresh
music exactness is 529/648; 119 cases have only subnormal differences. The music
cohort is 22 short 44.1 kHz WAV excerpts, about 74.24 unique seconds. See the JSON
and validation guide for precise denominators, maxima and state checks.

A new algorithm/control change needs relevant actual-format regressions and
fresh holdouts when making new reference claims. Cosmetic/doc/link changes need
appropriate source/data/asset checks instead of automatic new vendor captures.
Do not call finite numerical success universal, blind-listened or hardware
identity. The music study does not qualify arbitrary coalesced sub-ULP histories,
all DAWs/rates, uninterrupted hidden-history restore or new MPC CPU performance.
