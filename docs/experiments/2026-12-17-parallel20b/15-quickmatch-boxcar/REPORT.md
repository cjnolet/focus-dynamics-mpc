> Subsequent review blocks promotion of this original prototype and correctedv3. The periodic development target passed, but independent tests found arithmetic/resource failures, a fresh repeated-click level miss and a Mix0 guard counterexample. See [fresh review](../quickmatch-independent-review/REVIEW.md), [native engineering](../quickmatch-native-integration/REPORT.md) and [Mix0 review](../quickmatch-zero-authority-review/REVIEW.md). This report retains the original bounded experiment.

# Fixed one-second covariance Quick Match meter

**FIXED_FUNCTIONAL_DEVELOPMENT_TARGET_PASS_REQUIRES_INDEPENDENT_REVIEW**. All 24/24 quiet Mix35/full-wet targets reach the original 0.1 dB late-window objective after one click; 24/24 after three. The candidate retains 24/24 prior strong nonzero-Mix passes. This is a FOCUS functional development test. The installed IDX button algorithm remains unmeasured.

Only `include/focus/dynamics.hpp` changes in the private exact main1d4bb919 archive. The exact prior17 covariance patch was applied and its resulting header byte-verified before changing statistics. The fixed new window is N=round(sr) frames (1.000 second at original 44.1/48/96 kHz), equal weights for stereo Pdry, pre-gain Pwet, and dry/wet Cross. One vector of three-double frames is allocated in prepare; reset zeroes existing storage; running sums remove the overwritten frame and add the current frame. Startup averages populated frames. No meter history delays or feeds audio. The unused outputPower300ms EMA is retained unchanged. There was no meter-window sweep or after-result variant.

At click, the unchanged solver uses A=m²Pwet, B=2m(1−m)Cross, C=((1−m)²−1)Pdry and q=−½(B+copysign(√(B²−4AC),B)); positive gain a=C/q if B≥0, otherwise q/A. Output=clamp(20log10(a)−existing exact float AutoGain makeup,−30,+24). Existing zero-authority/silence/degenerate/root guards remain, with explicit finite dry/wet checks. No detector, shelf, gain smoothing, control, UI, wrapper, version or audio-routing change was made.

All original81 cases,243 primary clicks,150 endpoint probes and717 scored windows are retained. Fresh core, same frozen periods, same3s pre-click warmup and2s per click; primary post-click[1,2]s and diagnostic[.020,1.020]s windows unchanged. No clipped samples omitted or gain/time/phase fitting used.

| Group | Cases | Within0.1dB: first / third click | First-click error dB |
| --- | ---: | ---: | ---: |
| quiet_mix0 | 12 | 12 / 12 | +0.000000000 to +0.000000000 |
| quiet_mix100 | 12 | 12 / 12 | -0.000000433 to +0.000000431 |
| quiet_mix35 | 12 | 12 / 12 | +0.000000056 to +0.000000319 |
| strong_mix0 | 12 | 12 / 12 | +0.000000000 to +0.000000000 |
| strong_mix100 | 12 | 12 / 12 | -0.000000678 to +0.000000616 |
| strong_mix35 | 12 | 12 / 12 | -0.000000006 to +0.000000214 |

No quiet-target or prior-strong-pass failures.

All243 clicks keep other controls bitwise unchanged and Output finite/inrange: True. All6 silence guards pass: True. All24 Mix0 Output values remain unchanged: True. All18 representative37vs128 block streams and click values remain bitexact: True. Independent saved-array indexing reproduces all717 scores (max dB difference 0); all81 pre-click audio streams remain exact to prior17.

The complete243-action scalar file retains both the momentary unclipped covariance prediction and the later actual level. Quiet-target max absolute predicted residual is 4.32834291e-07 dB, and max absolute future-minus-momentary difference is 6.38308096e-08 dB. The original signals repeat every second; a one-second meter fits that fixed functional objective, and does not guarantee arbitrary future content. Clamping/limiting may make the quadratic objective unreachable. All3 over-unity cases remain unreachable, reported with bounds, clipped samples, predicted-vs-actual differences and errors; they are not counted as passes. This does not establish the vendor's estimator/window or an audible match.

Separate unused-button replay passes 224/224 complete streams, 74333834 channel samples uint32-exact to authoritative b95; original4483 full/named records, clipping and mean gates are therefore unchanged. Every reported latency remains zero; identical audio preserves existing signal onsets. This is separate engineering, not a vendor-behavior claim.

Runtime operator-new instrumentation finds 0 allocations during process, clicks and reset across7 sample-rate/rounding runs. Direct long-double ring resumming agrees within maximum relative error 1.96e-15; all9 finite/degenerate guard cases pass. Source inspection shows meter allocation only in prepare. This is core-only evidence; native ABI/state/UI compatibility and fresh acceptance remain for root review.

`PLAN-FREEZE.json` seals equations, original matrix/protocol/order, sources/libraries, prior17 evidence and701 original224 pins before outputs. `quickmatch-boxcar.patch` is the full exact-main diff; `boxcar-relative-to-covariance.patch` isolates the new statistics. `RUN.json`, `SCALAR-SUMMARY.json`, `ENGINEERING.json`, `UNUSED-BUTTON224.json` and finalpins retain outcomes. No Waves load, capture, production/nativeUI edit, device action, install, deployment or source promotion occurred. All arrays/binaries remain private. Final pins were written only after numerical log writers closed.

The ring payload costs 1,058,400 bytes at44.1kHz, 1,152,000 at48kHz, 2,304,000 at96kHz, and4,608,000 at192kHz per instance, plus metadata. MPC CPU and native memory compatibility were not tested. ASan+UBSan repeats the engineering checks with an empty sanitizer log. `RESOURCE-AND-SEAL-ADDENDUM.json` records those costs and verifies the original final seal before this reporting-only addition. `FINAL-PINS-V2.json` seals the complete final artifact set, preserving the original manifest.
