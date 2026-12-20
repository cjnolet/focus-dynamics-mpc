# Changelog

## 1.1.0 — unreleased

The plugin is named **Focus DX**. Documentation now focuses on using the plugin, with separate installation and build guides. Existing controls, preset names and saved-settings format are retained. Header controls move left to use the available space, and the Priority profile caption is removed.

MPC and the matching experimental desktop build now share the input-history model as well as the audio engine. This corrects the native frequency handoff during combined Priority, frequency, Tilt and shape automation. Parameter IDs and the existing saved-control envelope are retained; newly introduced frequency-delivery history initializes from recalled controls on project/preset load.

## 1.0.0

First stable MPC release: causal spectral dynamics, the single-page FreqHeads UI, corrected Priority line and extreme-value clipping safeguards. Preserves UID FQsg, 387 ordered parameters, four programs, state v2 and zero added plugin signal latency. Includes both ARM builds and MIT/third-party notices. See [release notes](docs/RELEASE-1.0.0.md) for validation scope and limits.
