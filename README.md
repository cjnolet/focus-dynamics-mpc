# FreqHeads FOCUS Dynamics

Experimental spectral dynamics for standalone MPC, with an optional macOS VST3. Version **0.5.2** makes a small correction to Knee transitions and targets the installed **IDX LIVE Intelligent Dynamics Stereo** reference. It adds **zero samples of plugin signal latency**. No delay is inserted to align it with standard IDX.

The VST3 also corrects decimal parameter-step rounding so the same requested settings reproduce the shared core. Its existing ranges, step selection, normalization curves and parameter IDs remain intact.

The original 0.5.0 validation found that eight fresh active comparisons reduced mean relative waveform RMS error by **42.4%** versus 0.4.2 after removing only that old comparator's declared delay. Mean peak error fell **32.8%**. All eight active cases failed strict sonic identity; see the current Knee tuning report for later results and retained limitations. Four control/range cases passed strictly in that original validation. These are finite sample-error results, not a perceptual similarity percentage.

FreqHeads branding, native UID `FQsg`, all parameter IDs/order, four native programs and version-2/239-byte state are preserved. The twelve audio controls retain IDX's names, physical units, ranges and defaults; native Quick Match remains a momentary thirteenth parameter. Host normalization curves are framework-specific.

- [0.5.2 Knee tuning and fresh acceptance](docs/LIVE-KNEE-TUNING-0.5.2.md)
- [0.5.1 endpoint calibration and independent validation](docs/LIVE-ENDPOINT-CALIBRATION-0.5.1.md)
- [Parameter-combination audit and rejected candidates](docs/LIVE-COMBINATION-AUDIT-2026-12-16.md)
- [Engine architecture, latency measurements and limits](docs/LOW-LATENCY-0.5.0.md)
- [Independent fresh validation](docs/LIVE-INDEPENDENT-VALIDATION-0.5.0.md)
- [Extended parameter audit and rejected candidates](docs/LIVE-PARAMETER-AUDIT-2026-12-16.md)
- [Controls](docs/USER_GUIDE.md), [behavior acceptance](docs/BEHAVIOR-ACCEPTANCE.md), [build/test](docs/BUILD.md), [installation](docs/INSTALL.md)

The causal core, actual native wrapper and signed VST3 have zero reported/measured fixed latency in the tested configurations. Frequency-dependent filter phase and dynamics attack/release remain measurable; they are separate from common signal delay. Audio-interface/MPC roundtrip latency and physical MPC CPU performance have not been measured. No hardware installation occurred.

Build the core with CMake and run CTest. Supply an external MPC Plugin SDK to build native/ARM32/ARM64, or JUCE 8 for VST3; see the build guide. Local package outputs are `mpc/plugins/FOCUS Dynamics/dist/focus-dynamics-0.5.2-mpc.zip` and `dist/focus-dynamics-0.5.2-macos-vst3.zip`. Generated binaries and licensed reference captures are not committed.

FOCUS contains an original analytic DSP implementation, not Waves binaries, reference audio or recovered impulse tables. The older Standard-IDX experiments and measurements remain historical records; their fixed-delay tests are archived and excluded from the Live engine's default suite. Hard transients, detector overlap, Priority/Tilt and exact Quick Match workflow remain matching work.
