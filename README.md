# FreqHeads FOCUS Dynamics

FOCUS is a stereo spectral dynamics effect for standalone Akai MPC. Shape frequency-dependent compression with a draggable Priority band, Bell/Low-Shelf/High-Shelf modes and independent Tilt. Speed, Knee, Auto Gain, Quick Match, Output and Mix provide quick control over dynamics and level. The causal engine adds zero samples of plugin signal latency.

[Download 1.0.0](https://github.com/cjnolet/focus-dynamics-mpc/releases/tag/v1.0.0) · [Installation](docs/INSTALL.md) · [Controls](docs/USER_GUIDE.md) · [Release notes](docs/RELEASE-1.0.0.md)

![FOCUS MPC interface](docs/images/mpc-1.0.png)

The image is an offline render of the owned MPC skin with actual native control values. It is not a device screenshot.

## Standalone MPC

- One touchscreen page, four Q-Link groups, draggable meter gain handles and live input/output spectra.
- Threshold turns from 0 to −48 dB for more compression; Speed defaults to 10 ms.
- Priority frequency/gain control, three shapes, independent Tilt, and a profile display with plot clipping.
- Four starting presets, saved-control recall, and the existing FreqHeads/FQsg identity with 387 ordered parameters.
- ARM32 and ARM64 builds; MPC OS 3.10.1 or later with External Plugin Support enabled. MPC Sample uses the six Knob FX mappings on firmware 1.4.0 or later.

Version 1.0.0 was verified by the owner on MPC XL after installation, complete 56-file readback and app restart. [Validation](docs/measurements/2026-12-20-release-1.0.0.json) records the versioned artifacts and test scope. Gen1 hardware, device roundtrip latency and measured MPC CPU benchmarks are not established.

## Source and validation

Owned FOCUS source is MIT licensed. [Build instructions](docs/BUILD.md) cover procedural core tests, the external MPC Plugin SDK, native/ARM builds and an optional experimental desktop VST3. Third-party notices accompany the MPC package. The desktop I100 feedback experiment remains an explicit build option; the MPC release does not enable it.

FOCUS was developed against IDX Live controls and finite audio/editor comparisons. Complete sonic identity across every setting, signal, host and lifecycle is not certified. The matching history and retained failures remain in [the H100 checkpoint](docs/EXPERIMENTAL-IDX-LIVE-H100.md), [desktop experiment](docs/I100-BUILDABLE-INTEGRATION.md) and [Priority display evidence](docs/MPC-IDX-PRIORITY-LINE.md). Licensed reference audio, vendor images, binaries and proprietary SDK implementation are not distributed in this repository.
