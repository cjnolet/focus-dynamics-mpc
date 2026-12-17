# Covariance Quick Match functional prototype

**Rejected: 22 of 24 quiet target cases pass after one click; the same 22 pass after three.** Both 48 kHz full-wet stereo tone/noise cases remain approximately 0.241 dB too quiet. The fixed target required every reachable quiet Mix 35 and Mix 100 case to reach 0.1 dB in the original late window. No estimator, window or coefficient changed after observing results. IDX's actual Quick Match button remains unmeasured.

Only the isolated core's statistics, reset and button calculation change from exact main `14090be`. The original dry-power meter is retained. Two double statistics measure wet power and dry/wet cross power with the same 300 ms smoothing coefficient; wet samples precede final gain, Mix and clipping. For current smoothed blend `m`, the button solves:

```text
A = m² Pwet
B = 2m(1−m) Cross
C = ((1−m)²−1) Pdry
q = −½(B + copysign(sqrt(B²−4AC), B))
a = C/q when B ≥ 0, otherwise q/A
Output = clamp(20 log10(a) − current Auto Gain makeup, −30, +24)
```

Auto Gain uses the exact existing float calculation and threshold quantization. Silence, zero authority, degenerate power and nonfinite roots leave Output unchanged. The process path adds two scalar smoothing updates; no audio FIFO, allocation, detector or shelf change is present. Runtime allocation instrumentation was not performed.

## Original functional matrix

All 81 original cases, 243 primary actions, 150 endpoint probes, controls and frozen input periods are retained. Each fresh core renders three seconds before the first click, then two seconds after each of three clicks. Scores use the original last second of each stage; the original 20–1,020 ms diagnostic is also retained. Clipping samples are included.

| Stratum | Cases | One / three clicks within 0.1 dB | One-click error, dB |
| --- | ---: | ---: | ---: |
| Quiet, Mix 100 | 12 | 10 / 10 | −0.241172 to +0.000180 |
| Quiet, Mix 35 | 12 | 12 / 12 | −0.032234 to +0.000062 |
| Strong initial Output, Mix 100 | 12 | 12 / 12 | −0.001136 to +0.000193 |
| Strong initial Output, Mix 35 | 12 | 12 / 12 | −0.000294 to +0.000058 |
| Mix 0, both strata | 24 | 24 / 24 | exactly zero |

Quiet Mix 35 improves from the original baseline's 0/12 to 12/12. Strong initial limiting cases improve from 0/24 to 24/24 across nonzero Mix settings. These benefits do not override the fixed quiet target's failures:

| Failing quiet case | One-click error, dB | Three-click error, dB |
| --- | ---: | ---: |
| 48 kHz, Mix 100, Manual, stereo tone/noise | −0.241172497 | −0.241167779 |
| 48 kHz, Mix 100, Auto Gain, stereo tone/noise | −0.241172497 | −0.241167779 |

Both failing targets are reachable and nonlimiting. The three over-unity cases remain unreachable because input RMS exceeds the absolute output ceiling; their one-click errors are −2.554333 to −2.548240 dB and remain reported. No unreachable case counts as a successful correction. Mix 0 already matched before the action and has no wet gain authority; all 24 cases retain Output unchanged.

All 243 actions preserve the other controls bitwise and keep Output finite and in range. All six silence guards pass. All 18 representative 37-versus-128-frame streams and click values are bit-identical. Independent indexing of saved arrays reproduces all 717 scored windows exactly; all 81 pre-click streams also match the original baseline exactly.

## Separate engineering with the button unused

All 224 original streams were replayed using raw 128-frame calls and exact control boundaries. Every complete output is uint32-identical to the authoritative current-main `b95` mapping: **74,333,834 channel samples, zero differences**. Therefore the original 4,483 full/named sonic records, clipping counts and aggregate gates are unchanged when the button is unused. This engineering pass does not override the functional rejection.

Reported latency stays zero; identical complete audio also preserves existing onset samples. Production source, native wrapper/UI, versions, saved-state contracts and devices were untouched. No reference-plugin load, new reference audio, gain/time/phase fit, deployment or fresh acceptance occurred. This core-only study does not certify the native ABI or establish audible identity.

`PLAN-FREEZE.json` pins the source, libraries, equation, all 81 cases, protocol and all 701 original regression pins before outputs. `SCALAR-SUMMARY.json`, `SCALAR-ADDENDUM.json`, `RUN.json` and `UNUSED-BUTTON224.json` retain complete outcomes. `quickmatch-covariance.patch` contains the minimal source diff; `FINAL-PINS.json` seals the lane. Dense arrays and binaries remain private. `REPORTING-CORRECTION.json` records a reporting-only correction from the generated report's mistaken 152 endpoint probes to the actual 150; numerical outcomes and frozen files are unchanged.
