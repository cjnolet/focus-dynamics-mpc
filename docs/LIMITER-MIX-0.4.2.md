# Limiter Mix routing correction in 0.4.2

Focus 0.4.1 clamps partial-Mix, high-Output signals that IDX allows above unity. With Mix 75 and Output +24 dB, two procedural inputs peaking at 0.82 produced IDX peaks of 2.75983 and 4.48823; Focus stayed near 0.98856. The routing-only candidate reduces their relative RMS errors from 0.394390/0.515449 to 0.001188/0.001328.

The measured model uses Mix before and after the existing limiter. Let `m` be the continuously smoothed Mix, `g` the smoothed wet gain, and `compressed` the compressor output:

```text
U = (1-m)*dry + m*g*compressed
limited = limiter(U)
Y = (1-m_end)*delay(U) + m_end*limited
```

`m_end` is the value that the existing 20 ms Mix smoother will reach at the end of each native control block, computed at its control latch and held throughout that block. Native blocks remain twice the limiter delay: 128 samples at 48 kHz and 256 at 96 kHz. Output gain keeps its existing 20 ms linear-amplitude smoothing and sampling phase. The two limiter branches have equal audio delay. Mix 100 retains the existing full-wet result; partial Mix can exceed the limiter ceiling, as observed in IDX. This change introduces no new coefficients.

Eight fresh holdouts were captured after the model, source, binaries, signals, settings, event frames and gates were frozen. They reserve Mix values 15/35/50/85, Output values −12/3/9/18/21 dB, new event phases and signals at 48/96 kHz. Raw automation retains declared latency and excludes only the initial conditioning segment; static and procedural probes use the reference host's one-shot latency compensation. No per-case alignment or gain fit is used.

| Frozen holdout | Rate | 0.4.1 relative RMS | Routing relative RMS | Routing peak error |
|---|---:|---:|---:|---:|
| Mix automation | 48 kHz | 0.23183095 | 0.00004467 | 0.00062048 |
| Output automation | 48 kHz | 0.23325921 | 0.00002098 | 0.00034845 |
| Static tone | 48 kHz | 0.28800687 | 0.00000583 | 0.00041544 |
| Active procedural mixture | 48 kHz | 0.20696188 | 0.00097419 | 0.00579888 |
| Mix automation | 96 kHz | 0.23190310 | 0.00002465 | 0.00031233 |
| Output automation | 96 kHz | 0.23311216 | 0.00001176 | 0.00017321 |
| Static tone | 96 kHz | 0.28807965 | 0.00000127 | 0.00018215 |
| Active procedural mixture | 96 kHz | 0.18294149 | 0.00111011 | 0.00692940 |

All six prospective gates pass: every case improves relative RMS and peak error; Mix automation improves relative RMS by at least 5× against both continuous and delayed final-Mix alternatives; Threshold 0 peak error stays below 0.005; Output automation relative RMS stays below 0.001; active procedural relative RMS stays below 0.02 and improves by at least 5× against 0.4.1.

Strict identity remains **0/8**. Every holdout fails the combined gate of relative RMS ≤ 0.0001 and absolute sample error ≤ 0.0001. Maximum peak residuals are 0.0006205 at Threshold 0 and 0.0069294 with active compression. Existing full-wet limiter/compression cases retain peak residuals up to 0.0277531. These finite tests do not establish sonic identity.

The original 248 comparison metrics are unchanged: 46 strict passes and 202 failures. All 96 procedural music comparison metrics are unchanged, including 2 strict passes and 94 failures. All 31 existing active-control outputs remain bit-identical. Core tests, the audio-callback allocation guard and ASan/UBSan checks pass. Active compression with strong Output and automated Mix remains bit-identical across callback sizes 1/37/128/2048 and after reset at 8/44.1/48/88.2/96/192 kHz.

Four literal measured scalar anchors cover steady Mix 75/Output +24 dB and the first native-block plateau after Mix 50→15 at 48/96 kHz. Two further dry-identity property guards transfer measured unclipped tonal Mix 0 transparency to DC input above unity; they are not direct captured DC means. The candidate passes all six, with maximum scalar error 0.00000132; 0.4.1 fails all six. Continuous final Mix fails the two plateau anchors by about 0.035, distinguishing the held block-end blend from a simple limiter relocation.

The patch changes routing and the second Mix state. Limiter law, synthesis geometry, Auto Gain law, Bypass selection, Bell/Tilt, parameter IDs/ranges/order and declared latency are unchanged. Static Bypass still matches delayed dry. Strong-boost, over-unity-input Bypass transitions remain unresolved; reference transients peak near 14.1, and this change does not fix them.

The [sanitized routing report](measurements/2026-12-16-limiter-mix-routing.json) records the frozen gates, scalar results, provenance and prototype hashes. Final native, ARM, VST3 and package evidence belongs in the separate integration audits. Captured IDX audio and dense prediction arrays remain local in ignored measurements.


## Final integration validation

All five configured tests pass normally and under ASan/UBSan. The six routing guards comprise four literal measured scalars and two dry-identity properties; the previous 0.4.1 core fails all six. Nineteen earlier measured dynamics observations remain passing. LeakSanitizer is unavailable on macOS.

Native/ARM32/ARM64 builds validate with zero errors/warnings. The native simulator passes 20 checks. Its average processing is 1.85% of one desktop core, worst block 4.57% at 128 frames/44.1 kHz; this is not MPC CPU testing. The actual native wrapper matches the core with zero sample difference in 96 automation replays. Its high-output partial-Mix profile reaches 2.012, so it exercises the corrected branch. State version 2/239 bytes, UID FQsg, 13 IDs/order/defaults/ranges and four programs are preserved.

The final signed VST3 passes 63 static renders and state/parameter checks. It is sample-exact to the core in the 31 existing active/edge/precision replays; the 21 gain-stage replays have maximum error 3.58e-7, and three buffer-size comparisons are exact. The new portable routing replay passes all eight cases and 24 segments, with maximum wrapper/core error 3.36e-8 relative RMS and 2.38e-7 peak. Six routing streams are sample-exact; two Output streams differ only by the stated float rounding. Original physical requests are retained, and readbacks, fixed latency, signature and source/bundle hashes pass before and after. Final core output matches all eight frozen predictions exactly.

The Auto Gain audit separately supports the existing unchanged law across 46 pairs/92 captures, including rate/onset/signal/level and truly active Hard compression checks without limiting. It does not establish exact loudness equality or verify Quick Match. Quick Match has no identified public action/accessible editor control; macOS denied window capture, and its reference action remains unverified. Host/body Bypass controls produce identical saved waveforms in the tested cases, confirming that the unresolved transition is not explained by choosing the other public Bypass ID.

No MPC device installation/restart occurred. New DSP/latency, project recall and deadlines on MPC hardware remain unvalidated.

## Evidence

- [Routing summary](measurements/2026-12-16-routing-summary.json), [frozen holdouts](measurements/2026-12-16-routing-holdout.json), [guard provenance](measurements/2026-12-16-routing-observations.json), [callback/reset checks](measurements/2026-12-16-routing-partition-reset.json)
- [Actual native](measurements/2026-12-16-native-automation-0.4.2.json), [active VST3](measurements/2026-12-16-vst3-active-automation-0.4.2.json), [gain-stage VST3](measurements/2026-12-16-vst3-gain-automation-0.4.2.json), [routing VST3](measurements/2026-12-16-vst3-routing-0.4.2.json), [final/frozen core parity](measurements/2026-12-16-final-core-parity-0.4.2.json)
- [Auto Gain](measurements/2026-12-16-autogain-audit.json), [Quick Match access limitation](measurements/2026-12-16-quickmatch-interface-feasibility.json), [Bypass identity](measurements/2026-12-16-bypass-public-identity.json)
- [Build/package hashes](measurements/2026-12-16-build-0.4.2.json); [portable replay instructions](BUILD.md)
