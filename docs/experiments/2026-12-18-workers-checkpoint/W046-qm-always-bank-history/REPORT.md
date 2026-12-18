# W046: always use the Quick Match history bank

**The one fixed always-bank model passes every assigned functional gate, but it is not qualified for promotion: a frozen numerical-validation gate fails.** The 8 control-history programs pass all 24 exact selected-command past-EMA checks, correcting W031's six first-click misses. No accepted E056 past pass or first/third future pass is lost. The later A/B objective remains distinct: both first-click Auto Gain future passes from W031 are lost. All eight W046 first-click future checks fail. These results do not settle the intended user semantics or establish the vendor button algorithm.

`PLAN-FREEZE.json` SHA256 `607101d8fbb799eac829d910b42bcdd1b993611d06d8aec7f37f3d2d56ce7269` was sealed before any scientific or synthetic output. The only model change against exact W031 is deletion of the six-line analytic clipping-loss shortcut in `counterfactualOutput`, plus its authority comment. Selection always scans the existing 65-node clipped-power bank for the first upward bracket, interpolates in manual amplitude, and otherwise chooses the nearest legal endpoint, with low winning ties. The original analytic calculation/guards remain, but its value is never selected as Output. Grid, 300 ms EMA, 20 ms virtual gain states, actual audio, moments, and now-unused clipping-loss collection remain unchanged. All seven other headers are exact W031. There was one model, no sweep and no retuning.

## Functional outcomes

The primary panel is the exact W042 eight programs, with the same full input and non-Output control history, 50/600 ms event leads, 5/7/9-second clicks, and original future windows. Legal constant-Output endpoint streams were freshly verified byte-exact against W042 before any W046 click. All 24 past and future targets retain W042's independently established reachability. For every actual chosen float32 Output, fresh C API and review cores replay it constantly from frame zero to the click. The independent meter uses the raw-float stereo 300 ms EMA, with unity reset gain and all original non-Output events. No gain fitting, priming, alignment, resampling, extra reset or clipped-sample omission occurs.

| History8 ±0.1 dB passes, clicks 1 / 2 / 3 | E056 | W031 | W046 |
| --- | ---: | ---: | ---: |
| Exact past EMA | 6 / 6 / 6 | 2 / 8 / 8 | 8 / 8 / 8 |
| Actual future rectangular RMS | 0 / 6 / 6 | 2 / 8 / 8 | 0 / 8 / 8 |

All W046 recent errors are at most 0.00933357628 dB. No E056 past pass or first/third future pass is lost. The two lost **W031**, not E056, future passes are the Auto Gain programs: their first future errors change from −0.01726432133 dB to +4.28361045888 dB and +0.44015532534 dB. Those failures remain reported; they are not waived by the E056 gate. An early progress message conflated the baseline names and was corrected before final reporting. No numerical result or gate changed.

| First click, event / lead | W046 past dB | W046 future dB |
| --- | ---: | ---: |
| Threshold / 50 ms | −0.00547506045 | −4.63268871110 |
| Threshold / 600 ms | −0.00226800615 | −1.17004661849 |
| Auto Gain / 50 ms | −0.00933357628 | +4.28361045888 |
| Auto Gain / 600 ms | −0.00672594121 | +0.44015532534 |
| Knee + Threshold / 50 ms | −0.00886386053 | −3.00715704355 |
| Knee + Threshold / 600 ms | −0.00358556568 | −0.65605979364 |
| Priority + Tilt + Mix / 50 ms | −0.00015976150 | −1.49214494854 |
| Priority + Tilt + Mix / 600 ms | −0.00154018155 | −0.15907195256 |

All history future samples remain included and none clips. Matching the full-history past therefore does not guarantee the level of later material after a recent parameter change. W042's context/semantic limitation remains.

The entire remaining fixed panel completed after the primary panel:

* DC16: all 48 past and 48 future checks pass. Maximum recent error is 0.01019066643 dB. Always interpolating introduces small errors where W031 could previously use its essentially exact analytic result; all remain inside the frozen 0.1 dB gate.
* Strong8: all 24 past checks pass, maximum error 0.00496388282 dB. All eight full button-output hashes equal W031. Its original five future misses, including four first/third misses, remain exactly unchanged. Future pass counts remain 6 / 7 / 6 and clipping totals ≥.989999 remain 138934 / 139013 / 138970. Legacy .99 counts remain separate.
* Quiet32: all 64 first/third passes remain. Maximum absolute future error is 0.01751385704 dB; maximum increase in absolute error against W031 is 0.01017704028 dB, below the frozen 0.02 dB limit.
* Diagnostic8: all original first-click Threshold-step future misses remain, now −0.55926506326 dB at 44.1 kHz and −0.56980061625 dB at 96 kHz. Original W031 errors −0.5582788033 / −0.5687827420 remain pinned alongside these results. All other diagnostic future checks pass.

Every command, window sum, error, positive or negative difference, both clipping counts and old W031/E056 comparisons remain in the case JSON. Macro means do not override failures.

## Frozen validation failure and withheld extensions

The reused W042 independent block closed-form EMA check was prospectively applied to every panel with an absolute 1e−12 power limit. It fails on 16 streams: the actual button stream and third selected-Output past replay in each of the eight 96 kHz constant-DC cases. Maximum discrepancy is **1.58939528205e−12**. The original result and threshold remain unchanged. This is an engineering/numerical-validation failure, while the frozen functional hypothesis passes. There was no build/runtime exception or incomplete fixed panel; this explains `scientific_failure=false`, `setup_failure=false`, and `development_eligible=false` in the original `RESULT.json`.

A separately frozen, scalar-only 90-digit Decimal diagnostic evaluates constant-input power as `float32(level)^2 * (1-(1-alpha)^N)` using the exact binary64 alpha from the meter. Its maximum discrepancy against the stored raw recurrence is 1.59862893350e−12, consistent with accumulated binary64 recurrence rounding at these stationary levels. It decodes/renders no audio, changes no threshold and grants no qualification. The failed check remains failed.

Consequently **W03632, 248 unused-button streams, domain/block/reset/allocation executables, and ASan+UBSan were not run**. Their exact conditional scripts, C++ sources and W036 wrapper/case fixtures were frozen before outputs, but are not claimed as validation. Root must establish a new prospective numerical-validation/engineering phase before considering promotion. No gate is waived here.

The completed runtime checks pass: all 216 commands mutate only Output, are finite/legal and agree with independent scalar reconstruction; no command selects analytic authority. All 72 paired pre-click hashes and 16 fresh no-button endpoint hashes are exact. All observed API latencies are zero; all FP scopes restore prior state and all audio is finite. The 96 actual selected-command C API past streams compare **88,704,000 channel samples bit-exactly** against 96 independent review-API streams. Raw/core input EMAs agree; maximum raw versus unrounded core output-power error is 4.59964179e−8, below the separate frozen 1e−7 limit.

The independent standard-library scalar/source audit passes **4,430 checks**, including preserving the failed numerical gate, withheld extensions and the two W031 future pass losses. Its successful audit is not a successful candidate qualification.

## Scope and artifacts

`always-bank-only.patch` is the minimal change against W031; `candidate.patch` is the full candidate against current E056. Candidate `dynamics.hpp` SHA256 is `b251bfd60661a45092b06a14e023cc822e6fa1cc53b8f983bf8d5d45b1abbc33`; private library SHA256 is `6bbe993c2bfa2f802b37814e5cd343a8cda22d5cfc865abfedfd42fb7c6ce65d`.

Fixed coverage is 72 programs, 16 endpoint streams, 72 button streams/216 clicks, 96 selected-command past C API streams and 96 independent parity streams. History input uses 128-frame procedural scratch; DC/strong inputs are generated one case at a time in memory, and quiet inputs are read-only memmaps. Candidate output is never saved as audio. No retained audio files/arrays or corpus were created.

All model data are seen development. No Waves/reference call, Git/index action, production/shared source edit, UI/native-wrapper promotion, device operation, install or restart occurred. No worker/subagent was spawned. No fresh independent native387/ARM/state/UI acceptance, hardware CPU, listening, audible identity, vendor-button equivalence or general future guarantee is claimed. Root owns further acceptance and any publication/promotion. The source is not merge-ready under this experiment's frozen gates.
