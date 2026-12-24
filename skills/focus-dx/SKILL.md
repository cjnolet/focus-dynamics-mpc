---
name: focus-dx
description: Help use Focus DX on MPC, build or develop its native and VST3 plugins, and assess waveform agreement with Waves IDX Live using the project's DSP Lab tooling and comparison objectives.
---

# Focus DX

Work in the canonical repository, `freqheads/focus-dx-mpc`. Find the checkout from
its Git remote rather than a remembered local path. Read its current version and
release status before describing a download, preview or test result.

## Clean up completed runs

Disk cleanup is part of completing every test, measurement and experiment.
Remove owned temporary artifacts as soon as the corresponding case or batch
finishes, including failed or interrupted attempts after saving their useful
failure evidence. Do not leave cleanup for another conversation or keep scratch
indefinitely for possible future reuse.

Before deleting scratch, save concise durable findings, including failures,
small scalar metrics/raw timing pairs needed to support claims, commands,
settings, seeds and source/input/artifact hashes. Preserve unique source changes
as maintained code or reproducible patches; reusable changes belong in DSP Lab.
Consolidate redundant logs and worker dumps instead of keeping entire scratch
trees. Reports must distinguish retained evidence from deleted temporary paths.

Use DSP Lab-owned workspaces and existing cleanup mechanisms; clean one case at
a time and use context managers or finally blocks so failures also release
files. Remove generated renders/audio, reference captures, sample arrays,
intermediates, disposable test hosts/binaries, object files, build/compiler
caches and experiment copies/worktrees once no active job needs them and unique
changes are saved. Recreate disposable artifacts from the retained recipe when
needed again. Do not add plugin-local generic cleanup infrastructure.

Delete only verified, owned scratch. Preserve Git stores, maintained source and
fixtures, user-provided originals, licensed/private source resources, active
work and explicitly retained release/rollback packages. Keep generated bulk data
only when the user requests retention or an established regression fixture
requires it; identify that reason and path. Never sweep shared temporary roots,
other agents' work, installed plugins or device files outside the existing
authorized scope. Verify cleanup actually completed and report any leftovers
and their reason instead of silently treating them as removed.

## Choose the relevant workflow

- **Use or install:** read [usage and installation](references/usage-and-install.md)
  and the checkout's `docs/USER_GUIDE.md` / `docs/INSTALL.md`.
- **Build or develop:** read [development and builds](references/development-and-build.md)
  and `docs/BUILD.md` / `docs/DEVELOPMENT.md`.
- **Compare or tune:** also read [comparison objectives](references/comparison-objectives.md),
  `docs/VALIDATION.md` and `docs/validation/summary.json`. Consult
  `docs/EXPERIMENTS.md` before reviving an earlier approach.

When no checkout is available, start at
[the documentation index](https://github.com/freqheads/focus-dx-mpc/blob/main/docs/README.md).
The human guides are authoritative for current commands; the references here
capture the decisions and constraints that are easy to miss.
Resolve automation paths from the current checkout before using command
examples. Installed skill references can outlive a repository layout change;
the current build guide and tracked files determine the actual paths.

## Required infrastructure boundary

**Use pinned FreqHeads DSP Lab for any and all custom reusable infrastructure.**
This includes hosting, signal generation, audio/file I/O, native transport,
metrics, scheduling, provenance, inspection, temporary workspaces, cleanup and
reusable build/test/report automation. Established external tools such as CMake,
the MPC SDK, JUCE and plotting libraries remain dependencies; custom shared glue
belongs in DSP Lab.
Check the installed pin's APIs before implementing a helper.

If a reusable capability is missing, develop and test it in
[`freqheads/dsp-lab`](https://github.com/freqheads/dsp-lab), follow the authorized
review/publication workflow, then update `requirements-dsp-lab.txt` to its reviewed
full commit. Prepare an upstream patch if publication is unavailable; do not
solve that constraint by copying a generic framework into Focus. Preserve each
existing experiment's original tooling pin.

Focus retains its sound-specific DSP composition, parameter semantics, probe recipes, acceptance objectives,
plugin-specific adapters and presentation of Focus results. Extract any report
logic intended for reuse across plugins into DSP Lab too. Thin compatibility
entry points may call DSP Lab. They must not reimplement its shared components.

## Keep the product and evidence consistent

- Share `focus::Dynamics` and the control-history implementation across matching
  native/VST3 paths. Parameter delivery and host notifications still need actual
  adapter tests; core equality alone is insufficient.
- Preserve `FreqHeads`, native UID `FQsg`, all 387 ordered native IDs, four programs,
  existing state tags/extensions and VST3 identities. Build flags such as
  `FOCUS_*` and legacy published filenames are compatibility names, not branding
  text to recase. Current visible branding is **Focus DX**.
- The matching desktop path requires `FOCUS_EXPERIMENTAL_I100_FEEDBACK=ON`; it
  remains OFF by default. Its host/controller bridge is experimental and has
  format-specific synchronization. Native bounded-acquisition evidence does
  not qualify that bridge or arbitrary control writers.
- Target IDX **Live** and low latency. Measure latency separately from filter
  phase and host capture behavior. Do not add reference buffering delay to make
  Focus appear to match.
- Keep music windows, tails, fresh reference captures, cached replays, format
  parity and listening evidence distinct. Report failing cases and limits along
  with improvements. Numerical success on selected cases is not a universal
  perceptual similarity score.

Use checks appropriate to the changed layer. Documentation and presentation
changes need link/data/asset checks; control or DSP changes need relevant actual
format comparisons and regression coverage. Reference captures, audio and dense
sample arrays stay local. Generate, score and clean transient test audio one case
at a time through DSP Lab.

## Prefer reusable DSP building blocks

Before adding or changing runtime audio code, inspect DSP Lab's
[runtime DSP API](https://github.com/freqheads/dsp-lab/blob/e7ed8b6bdfff04e5ea280a23a2f020f4bece1d47/docs/RUNTIME_DSP.md).
Reuse a maintained block with explicit arguments for sample type, coefficients,
thresholds, interpolation, smoothing cadence/settling, arithmetic policy and
lookahead when those describe a genuine common mechanism. If a needed reusable
mechanism is missing, extend and document DSP Lab, then integrate its immutable
commit. Do not create plugin-local copies, sibling-source fallbacks or switches
on plugin names in shared code.

Keep signal-chain topology, sound-specific coefficient/transfer design, control
mappings, tables, state/presets and acceptance policy in the plugin. Distinct
algorithms can share low-level kernels without merging their behavior. Preserve
Float/double precision, explicit FMA/grouping, approximations, denormal/nonfinite
handling, update clocks, reset/warmup/tails, stereo linking and measured/reported
latency. A generic replacement with similar controls is not a neutral refactor.

For a behavior-preserving extraction, run the consumer's
`tests/runtime_reuse.py` (and its SDK argument when required) against its frozen
pre-extraction commit with the same compiler recipe. Require exact unfitted
output for the declared same-platform cohort; include automation, reset, silence,
tails, rate/block changes and opt-in profiles affected by the change. Run real
wrapper/native tests too. State remaining host, ARM/device, CPU and listening
limits; do not infer universal sound parity from one cohort.

Document each shared API's signature, units, bounds/preconditions, arithmetic,
state/reset, ownership, allocation/error behavior and latency in DSP Lab's
runtime API reference, with a runnable example and behavioral checks. Document
each consumer's settings and rationale in `docs/RUNTIME_DSP.md`. Keep shared
headers a build dependency; compiled plugins require no Python or shared runtime
installation. Follow the consumer's pinned build instructions and rebuild when
that pin changes.

Preserve numerical call boundaries when extracting inlined DSP. A standalone
kernel can match while the complete engine differs under another compiler;
compare both levels with production flags. A fixed-size shared plan can retain
the original combined algorithm boundary when smaller helper calls cannot.
