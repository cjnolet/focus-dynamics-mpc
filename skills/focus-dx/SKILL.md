---
name: focus-dx
description: Help use Focus DX on MPC, build or develop its native and VST3 plugins, and assess waveform agreement with Waves IDX Live using the project's DSP Lab tooling and comparison objectives.
---

# Focus DX

Work in the canonical repository, `freqheads/focus-dx-mpc`. Find the checkout from
its Git remote rather than a remembered local path. Read its current version and
release status before describing a download, preview or test result.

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

Focus retains its DSP, parameter semantics, probe recipes, acceptance objectives,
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
