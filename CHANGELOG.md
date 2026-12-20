# Release notes

## 1.1.0 — unreleased

The source version is named **Focus DX**. The published 1.0.0 files keep their
original names. Before testing a source build, follow the
[upgrade and rollback instructions](docs/INSTALL.md#testing-an-unreleased-source-build).

- Fixes eight native combined-control automation mismatches by sharing the
  control-history model with the matching experimental desktop build.
- Protects a newer Frequency request from feedback based on an older control context.
- Preserves partial-state Frequency recall and treats invalid program selections as no-ops.
- Keeps the one-page interface, moves header controls left, and removes the old
  Priority-profile caption. Large filmstrips are tiled to fit MPC image limits.
- Uses **Focus DX** casing, including the MPC title, and the canonical
  `freqheads/focus-dx-mpc` repository links.
- Consolidates user/developer documentation and shares reusable experiment
  infrastructure through pinned FreqHeads DSP Lab.

UID, ordered native parameter IDs, programs and saved-control formats are
preserved. Loading settings initializes the new Frequency history from the
recalled controls; it does not continue every private processing history.

The latest [validation](docs/VALIDATION.md) covers Mac-hosted native and
experimental VST3 builds. **1.1.0 has not been verified on MPC hardware.**

## 1.0.0 — published

First stable MPC release under the name **Focus Dynamics**:

- Causal spectral dynamics with zero added plugin buffering latency.
- Single-page FreqHeads interface, four programs and Q-Link mappings.
- Priority Bell/shelf display corrections, graph clipping and gain controls.
- ARM32 and ARM64 packages with MIT and third-party notices.

The owner verified the exact release on **MPC XL, OS 3.11.0.12**, including audio,
Priority extremes, settings and project recall. That hardware result applies to
1.0.0. The [download](https://github.com/freqheads/focus-dx-mpc/releases/tag/v1.0.0)
and its five published assets are unchanged.

Earlier 0.x versions were development checkpoints. Their useful findings and
rejections are summarized in [Experiment history](docs/EXPERIMENTS.md), with
links to the original reports.
