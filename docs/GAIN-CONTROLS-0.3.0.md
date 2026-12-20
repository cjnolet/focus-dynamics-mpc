# Gain controls, 0.3.0 DSP preview

Historical checkpoint. See [the 0.4 structural engine](STRUCTURAL-ENGINE-0.4.0.md) for the current preview.

Focus now reproduces the measured wet-gain/Mix routing and control response much more closely. It is still not sonically identical to IDX: the original static suite remains at 42 passes and 206 failures out of 248 comparisons. This preview changes gain controls, not the spectral bank or limiter.

## Corrections

Output and Auto Gain scale only the wet branch, before parallel Mix. Their combined amplitude target passes through one 20 ms one-pole; Mix independently smooths its normalized value with the same time constant. A settled Mix of zero therefore preserves dry audio even with +24 dB Output and Auto Gain enabled.

Targets latch at the last sample of a native control period: 128 samples at 44.1/48 kHz, 256 at 96 kHz and 512 at 192 kHz. States advance after processing audio. Reset starts at unity gain and fully wet Mix; no delay queue or startup-specific clock phase is used. The clock and filter states survive host block boundaries. Tiny remaining differences snap to the target to avoid denormal decay.

Hard-knee Auto Gain requires its own measured law, `max(0, (-threshold - 14.4) / 3.05)` dB; Soft retains `max(0, (-threshold - 2.4) / 4.14)` dB. Separate threshold measurements and Speed 1/400 checks support the distinction.

## Reference protocol

Dynamic captures use a fresh licensed IDX instance and `reset=False` from the first streaming call. The initial segment must reach the configured buffer size. An initial `reset=True` streaming call silently advances the reference by its latency while flushing, and a short initial segment can cause reprepare on the next call. Both artifacts produced misleading earlier timing models. The [native clock audit](GAIN-CLOCK-AUDIT.md) records the corrected protocol and exclusions.

All gates require relative waveform residual at most -80 dB and peak sample error at most 0.0001. No per-case alignment, gain normalization or phase fitting is applied. Raw streaming comparisons retain the plugins' measured audio latency.

## Numerical results

| Test set | 0.2.4 | 0.3.0 candidate |
|---|---:|---:|
| Original static controls, 248 comparisons | 42 strict passes | 42 strict passes |
| Procedural instrument mixtures, 48 kHz, 32 clips: mean relative residual | 0.0673162 | 0.0616663 |
| Independent procedural mixtures, 44.1 kHz, 32 clips | 0.0796130 | 0.0728838 |
| Parallel Auto subset, 48 kHz | 0.0828081 | 0.0376091 |
| Parallel Auto subset, 44.1 kHz | 0.1002125 | 0.0463791 |
| Shelf mixtures, 32 clips | 0.0502427 | 0.0502427 |

Neither procedural set has an individual regression. These are synthetic instrument mixtures, not a recorded-music listening assessment. The original 208 active comparisons average 0.0477628 relative residual, effectively unchanged.

Forty-eight valid early Output events and three startup sequences independently validate the native clock. Sparse observed IDX ratios are committed as a C++ regression test; the old instantaneous-gain and rejected mixed-phase implementations fail it.

Nine new low-level Hard-knee cases validate gain-stage automation below compression onset. They use three selected combinations (-21 dB/Speed 1/buffer 32, -27 dB/Speed 10/buffer 128, -39 dB/Speed 400/buffer 512) at each of 44.1/48/96 kHz, with fresh signals and combined Output/Auto/Mix events. This is not a Cartesian sweep or validation of active Hard compression. All nine pass both strict gates, with residuals -90.49 to -99.58 dB and peak error no greater than 1.172 e-6. This set was captured after freezing the final candidate without further coefficient fitting.

All twelve broader automation cases improve. Six pass strictly: three uncompressed Output/Mix and three Hard Auto cases. The Hard -36 dB cases helped reveal the knee distinction and are not independent validation of that law; the nine off-grid cases above are separate. Soft Auto retains roughly 0.00229 relative residual from the spectral DSP. Strong limiting still fails: at 48 kHz relative residual falls from 0.41243 to 0.15216, and at 96 kHz from 0.40698 to 0.16119. Those remain substantial errors.

## Integration and scope

The core, MPC adapter and VST3 retain the same public controls, ranges, defaults, IDs/order, native UID FQsg and latency (1343 samples at 44.1/48 kHz, 2687 at 96 kHz). Version 0.3.0 distinguishes this DSP preview from the separate UI-only 0.2.7 hardware build, which retained the older DSP. New DSP/latency has not been validated on MPC hardware. This work does not merge the concurrent UI checkout or install anything.

Core/control tests cover observed startup ratios, boundary events, zero-length calls, block sizes 1/37/512, dirty reset, wet-only routing, measured Auto ratios and allocations. Integrated tests also pass AddressSanitizer and UndefinedBehaviorSanitizer. LeakSanitizer is unavailable on this macOS platform. Both ARM binaries pass SDK validation. The native simulator passes all 20 checks with no warnings; measured desktop average CPU is approximately 0.84% at 128 frames/44.1 kHz, not an MPC CPU measurement. The VST3 passes 63 static core comparisons and state/parameter checks. The actual native dylib is bit-identical to the core in 96 automation replays (576 events), including state-load/resume resets, regular/irregular blocks and in-place/separate buffers. The final signed VST3 matches the core in all 21 automation replays (worst peak error 2.98 e-7) and passes all nine low-level gain-stage reference gates. Six broader Soft/limiting cases still fail reference identity as expected. Native impulse latency is measured at 1343/1343/2687 samples. Three additional VST3 checks are bit-identical across buffers 37 and 512.

The [filterbank investigation](FILTERBANK-RESEARCH.md) identifies a remaining structural difference. Window, Bell and limiter experiments were deferred after broader regressions; they are not part of 0.3.0.

## Evidence and reproduction

- [Integrated static controls](measurements/2026-12-15-gain-static-main.json) and [extra static controls](measurements/2026-12-15-gain-static-extra.json)
- [48 kHz procedural mixtures](measurements/2026-12-15-gain-musiclike-holdout.json) and [44.1 kHz independent mixtures](measurements/2026-12-15-gain-musiclike-holdout-v2.json)
- [Shelf mixtures](measurements/2026-12-15-gain-shelf-mixtures-holdout-20261215.json)
- [Build, package and source hashes](measurements/2026-12-15-build-0.3.0.json)
- [Actual native wrapper automation](measurements/2026-12-15-native-automation-0.3.0.json) and [signed VST3 automation](measurements/2026-12-15-vst3-automation-0.3.0.json)
- [Off-grid controls and results](measurements/2026-12-15-gain-hard-offgrid.json)
- [Broader automation replay](measurements/2026-12-15-gain-chain-replay.json)
- [Native clock audit](measurements/2026-12-15-gain-clock-audit.json)
- [Sparse measured startup goldens](measurements/2026-12-15-native-gain-clock-goldens.json)

Build and run `ctest --test-dir build --output-on-failure`. Existing `scripts/verify_reference.py`, `scripts/verify_musiclike.py` and `scripts/validate_vst3.py` reproduce static comparisons with locally captured inputs. Full private gain experiments, frozen final headers, host source, binaries and scripts are preserved under ignored `measurements/gain-controls-v030`; reference manifests/audio remain under the named gain datasets. They are excluded from Git. Numerical reports record source, binary and reference hashes. Finite passing tests do not establish universal or perceptual identity.
