# Structural engine, 0.4.0 preview

FOCUS 0.4 replaces the former WOLA approximation with an original analytic FIR bank, a per-sample rectified detector and measured gain laws. The integrated source and actual plugin formats were verified on December 16, 2026. Audio controls, ranges/defaults, IDs/order, native UID FQsg and reported latency are preserved. FOCUS is still not sonically identical to IDX.

## Measured structure

Independent MID/SIDE experiments separate gain movement from filter ringing. The supported detector uses absolute-value rectification and asymmetric one-poles: attack is Speed milliseconds; release is max(10, 2 × Speed) milliseconds. Both include a low-band factor approximately max(1, sqrt(500 / band-center-Hz)). New phases, unused speeds and 44.1/96 kHz checks support this structure and zero extra gain delay. Remaining filter-shape error limits transient identity.

Hard gain follows min(1, T/L), while Soft follows T/(T+L). Cross-threshold measurements support decimal conversion T=10^(threshold/20); an early binary-threshold interpretation was rejected. A small fitted detector/synthesis normalization difference remains.

The analytic synthesis generator uses normalized sinh-rational profiles, a dense inverse FFT, finite support and a Kaiser window. Parameters were frozen before two new individual-band checks. Sixteen processing bands combine the lowest three analytic profiles into a lowpass; this is a modeling choice, not an assertion about IDX's internal band count. Control-band centers remain separate from synthesis geometry. No measured impulse tables or reference samples enter the source.

Uniform partitioned convolution and four-band batching preserve the full-convolution model while reducing desktop CPU. The leading zero and final positive support tap are retained. Latency remains 1343 samples at 44.1/48 kHz and 2687 at 96 kHz.

Output/Auto Gain and Mix retain 0.3's wet-only routing, native target clock and 20 ms smoothing. Threshold uses separate 20 ms states for forward amplitude T_s and inverse threshold Drive. A minimum per-band gain T_s^8 predicts the smooth return to dry at zero and removes a delayed jump found during review. Knee blends Hard/Soft gains with 20 ms response; Speed coefficients change only at native latches. Effective Threshold is quantized to 0.1 dB with ties away from zero. A bounded float tolerance preserves half-ties through host normalization, and both formats display the canonical value. All captured precision cases retain their original requested values.

## Waveform results

| Mean relative waveform residual | 0.3.0 | 0.4.0 |
|---|---:|---:|
| Original 208 active comparisons | 0.0477628 | 0.0152327 |
| Procedural music, 48 kHz, 32 clips | 0.0616663 | 0.0156878 |
| Independent music, 44.1 kHz, 32 clips | 0.0728838 | 0.0179495 |
| Shelf mixtures, 32 clips | 0.0502427 | 0.0159264 |

The original active mean improves 68.1%. Strict passes increase 42→43 out of 248; 205 still fail. Against 0.3, 178 active cases improve, 22 regress and 8 remain unchanged. Both procedural music sets improve every clip; the shelf set has two individual regressions. Negative Tilt, selected Bell settings, stereo envelopes and limiting remain material differences. Procedural clips are synthetic instruments, not a recorded-music listening test.

Conditioned Threshold/Speed/Knee automation residuals fall from 0.307022/0.0526369/0.0351864 to 0.000458145/0.000926719/0.00308192. Fresh mixed 44.1 kHz/Knee 48 kHz/mixed 96 kHz cases fall from 0.191752/0.0365832/0.379065 to 0.00717910/0.00541935/0.0125137. All six improve against 0.3 and still fail strict identity. One small regression versus an intermediate old-generator staged experiment remains on mixed 44.1 kHz; it is preserved in the reports.

The strict gate requires both relative residual at most −80 dB and peak sample error ≤0.0001. No time/phase adjustment, arbitrary gain normalization or per-case correction is applied. Finite passing cases do not prove universal or perceptual identity.

## Integration validation

All four configured CTests pass. They cover allocation guards, controls, reset, zero-length calls, stereo/anti-phase, limiting, variable blocks and multiple rate boundaries. Sixteen sparse measured-reference observations pass, including three zero-return anchors; 0.3 fails twelve of the original thirteen-observation subset. Their tolerances allow remaining shape error and are regression guards, not identity gates. A separate return-to-zero test reproduces the rejected 610 ms jump and passes the fix. Fractional Threshold tests include actual host float roundtrips.

All four tests pass AddressSanitizer and UndefinedBehaviorSanitizer. LeakSanitizer is unavailable on this macOS platform. SDK native/ARM32/ARM64 builds validate with zero errors/warnings. The native simulator passes 20 checks with zero warnings. Actual native-wrapper/core automation is bit-identical in 96 replays across three rates, 576 timeline events and 948 parameter setter calls, including state-load/resume resets and both buffer layouts.

The final signed VST3 is bit-identical to the core in 31 active/zero/near-zero/precision replays. Another 21 gain-stage replays differ by at most 2.98e−7; three buffer-size comparisons are bit-identical. All 63 static/core renders and host state/parameter checks pass. Nine quiet Hard gain-stage reference cases pass below compression onset; they do not validate active Hard compression. The separate 31 active/edge collection has nine named conditioned reference passes and 22 failures. The 21 gain-stage collection has 18 reference passes and three limiting failures.

An early wrapper audit caught host numeric inversion of rounded display text: e.g. requested Speed 23 became 23.05. Final audits use the plugin's declared public normalized range conversions and retain physical requests for the independent core. They record raw/display values and never replace requested controls with readbacks. A second helper error involving Output's implicit center-zero skew was also caught and fixed before final runs. Both failed proofs remain local.

Partitioning/batching reduce the naive prototype from about 12.2%→1.85% desktop processing at 48 kHz and 26.1%→3.74% at 96 kHz. The final native simulator averages 1.76% of one desktop core at 128 frames/44.1 kHz. These are not MPC CPU or deadline measurements. New DSP/latency, project operation on hardware and recorded-music listening remain unvalidated. No device installation occurred.

Legacy scalar Calibration hooks were unused by the structural model and are retired. Historical fitting needs an archived pre-0.4 renderer; these hooks were never plugin controls.

## Evidence

- [Integrated static results](measurements/2026-12-16-structural-static-main.json) and [extra controls](measurements/2026-12-16-structural-static-extra.json)
- [48 kHz music](measurements/2026-12-16-structural-musiclike-holdout.json), [44.1 kHz music](measurements/2026-12-16-structural-musiclike-holdout-v2.json), [shelf mixtures](measurements/2026-12-16-structural-shelf-mixtures-holdout-20261215.json)
- [Actual native automation](measurements/2026-12-16-native-automation-0.4.0.json), [active VST3](measurements/2026-12-16-vst3-active-automation-0.4.0.json), [gain-stage VST3](measurements/2026-12-16-vst3-gain-automation-0.4.0.json)
- [Final core audit](measurements/2026-12-16-final-core-audit.json), [scope](measurements/2026-12-16-final-core-parity-scope.json), [Threshold precision review](measurements/2026-12-16-threshold-precision-review.json)
- [Measured observations](measurements/2026-12-15-measured-dynamics-observations.json), [neutral anchors](measurements/2026-12-15-measured-neutral-observations.json)
- [Detector structure](measurements/2026-12-15-continuous-detector-summary.json), [rate checks](measurements/2026-12-15-detector-cross-rate.json), [gain laws](measurements/2026-12-15-static-law-summary.json), [generator holdouts](measurements/2026-12-15-final-generator-holdout-summary.json)
- [Build and package hashes](measurements/2026-12-16-build-0.4.0.json)

Raw references, dense kernels, sources, binaries and rejected alternatives remain under ignored measurement archives. No reference audio/tap representation is published in Git or packages. See [build instructions](BUILD.md) for portable replay commands.
