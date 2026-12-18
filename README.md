# FreqHeads FOCUS Dynamics

Experimental spectral dynamics for standalone MPC, with an optional macOS VST3. Engine version **0.5.0** replaces the delayed FFT engine with causal filters and targets the installed **IDX LIVE Intelligent Dynamics Stereo** reference. It adds **zero samples of plugin signal latency**. No delay is inserted to align it with standard IDX.

Eight fresh active comparisons reduce mean relative waveform RMS error by **42.4%** versus 0.4.2 after removing only that old comparator's declared delay. Mean peak error falls **32.8%**. All eight active cases still fail strict sonic identity. Four fresh control/range cases pass strictly. These are finite sample-error results, not a perceptual similarity percentage.

The **0.5.5 MPC UI** enlarges labels, units, scales and gain readouts for the MPC screen, with heavier text and brighter secondary labels. It uses larger Threshold, Speed and Mix knobs with values on their faces, a single touchscreen page, integrated blue/purple input/output meter handles, compact switches and a Tilt wheel with filter-curve icons. The knob faces, values and unit labels all support vertical drag. [Layout and validation details](docs/UI-ONEPAGE.md). The desktop editor is unchanged. Version 0.5.5 adds the independently reviewed fractional-Knee transition correction while retaining the installed 0.5.0 audio shelf endpoints. [Regression and compatibility results](docs/SONIC-UI-0.5.5.md).

The unreleased desktop parameter correction preserves legal decimal settings through float host transport and keeps Speed continuous, including distinct 1.499 and 1.501 ms requests. Its DSP and current MPC wrapper are unchanged. [Desktop parameter verification](docs/DESKTOP-PARAMETER-PRECISION.md).

Quick Match now accounts for partial Mix, limiting and recent parameter changes, while preserving an already matched Output. The [recent-level validation](docs/QUICK-MATCH-RECENT-VALIDATION.md) records 72/72 public checks, unchanged button-unused audio, zero added latency and the remaining future-level limitations. The [48-worker research checkpoint](docs/experiments/2026-12-18-workers-checkpoint/README.md) preserves the ongoing IDX Live campaign’s measured failures and rejected proposals.

The [100-experiment campaign](docs/experiments/2026-12-17-parallel100/README.md) adds a reviewed stationary-burst stability repair. A procedural test reproduces a late 26-fold power surge on the previous core and stable output with the repair. [Scope, validation and retained diagnostic failures](docs/LIVE-STABILITY-100-EXPERIMENTS.md). Exact and audible sonic identity with IDX Live remain unverified.

FreqHeads branding, native UID `FQsg`, original parameter IDs/order, four native programs and state version 2 are preserved. Display parameters and Input gain are appended; the current native adapter exposes 387 parameters and 8944-byte state chunks. The twelve audio controls retain IDX's names, physical units, ranges and defaults; native Quick Match remains a momentary thirteenth parameter. Host normalization curves are framework-specific.

- [Stability research and rejected startup candidate](docs/LIVE-STABILITY-RESEARCH-2026-12-17.md)
- [Current engine, latency measurements and limits](docs/LOW-LATENCY-0.5.0.md)
- [Independent fresh validation](docs/LIVE-INDEPENDENT-VALIDATION-0.5.0.md)
- [Controls](docs/USER_GUIDE.md), [behavior acceptance](docs/BEHAVIOR-ACCEPTANCE.md), [build/test](docs/BUILD.md), [installation](docs/INSTALL.md)

The causal core and current native wrapper have zero reported/measured fixed latency in local checks. The desktop parameter-precision build has separate local waveform, state and zero-latency verification; see its report above. Frequency-dependent filter phase and dynamics attack/release remain measurable. Audio-interface/MPC roundtrip latency and physical MPC CPU performance have not been measured. UI 0.5.4 was installed and its knob gestures confirmed; the 0.5.5 DSP update has not been installed.

Build the core with CMake and run CTest. Supply an external MPC Plugin SDK to build native/ARM32/ARM64, or JUCE 8 for VST3; see the build guide. The SDK assembles the MPC plugin under `mpc/plugins/FOCUS Dynamics/build/FreqHeads - VST - FOCUS Dynamics/`. Generated binaries and licensed reference captures are not committed.

FOCUS contains an original analytic DSP implementation, not Waves binaries, reference audio or recovered impulse tables. The older Standard-IDX experiments and measurements remain historical records; their fixed-delay tests are archived and excluded from the Live engine's default suite. Hard transients, detector overlap, Priority/Tilt and exact Quick Match workflow remain matching work.
