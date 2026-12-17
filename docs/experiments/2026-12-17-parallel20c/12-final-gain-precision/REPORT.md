# Double analytic final Output/Auto Gain amplitude

Rejected: replacing only the final gain target's float lookup with double analytic `pow` slightly worsens every isolated Output-step target. No production change qualifies.

The private source-only archive is exact main `6212b59`. The sole source difference is `gainTarget=std::pow(10.,double(p.output+makeup)/20.)`. The existing **float** Output-plus-makeup addition, float makeup law, 20 ms double smoother, threshold and curve converters, detector, shelves, clamp, Mix and Bypass stay unchanged. Prior analytic-curve and root studies modified other conversions and retained this master lookup, so this is a distinct approximation test. Double mathematical precision does not imply a closer vendor match.

The prospective 63-stream panel contains COMMON8 followed by all inventory-order cases selected by Output/AutoGain/Mix/Bypass name or changing control fields. Selection used controls and names before reading reference arrays. Three quiet neutral/manual Output-step streams at 44.1/48/96 kHz form the frozen target: at least 1% lower mean relative RMS, with no individual target RR increase above 1e-8. All common regression gates also apply. The whole fixed panel completed after target failure; no replacement variant or fit was tried.

| Measure | Baseline | Candidate |
| --- | ---: | ---: |
| Three isolated Output steps, mean RR | 7.678280007567448e-6 | 7.681991302843953e-6 |
| Three isolated Output steps, mean ABS | 2.6710471021112184e-7 | 2.6722454221701756e-7 |
| Panel63 mean RR | .3629387933151525 | .36293879374155996 |
| Panel63 mean ABS | .024210496390097015 | .024210496240496194 |
| Panel63 mean peak error | .22201630117758042 | .2220163021236859 |

All three target streams become slightly worse. The panel RR increase is about 4.2641e-10, exceeding the frozen 1e-10 nonincrease allowance. The small mean ABS improvement does not override the target and RR failures. There are **zero strict losses, zero material RR/peak regression records and zero increased unexpected-clipping counts** under either .989999 or legacy .99 conventions. All positive deltas remain in `RUN.json`; these are tiny differences, not an audibility finding.

Coverage is 63 full streams plus 1,811 original named windows, with two supplemental startup-prefix aliases kept separately. All reference samples, clipping, zero-energy/undefined-RR flags and exact original bounds/projections remain. Every selected private baseline rerender is uint32-exact to the authoritative current-main b95 prediction mapping, and its saved scalar scores match before candidate audio. Historical `case.prediction` arrays were not used. Full224 and nested193/192,195/194,199/198,224/223 means were not earned and remain unevaluated.

Engineering passes normally and under ASan+UBSan: 1,260 actual first-gain-update checks at seven rates from 8 to 192 kHz compare against an independent `exp(log(10)*dB/20)` oracle, using the preserved float dB sum and a prospective 2e-14 scaled tolerance. Maximum gain-update error is 2.22045e-16; sanitizer stderr is empty. Eleven COMMON8/target streams are bit-exact across raw37/raw128 blocks and fresh-instance repeats. All API latency readings stay zero and all 126 channel-onset rows retain baseline defined/undefined results at the fixed 1e-12 threshold. No signal queue, alignment, gain/phase/time fit, priming or resampling was added.

`SOURCE-PARITY-AUDIT.json` checks every archived tracked source path; only the one dynamics line differs. The 387-parameter MPC wrapper, 15 persistent controls, four programs, FQsg, FreqHeads, statev2/8944 and version are preserved by unchanged source. Native/ARM/UI/state runtime compatibility and MPC CPU were not tested. A second scalar implementation rescored all 3,752 model/record comparisons from saved arrays, using sums of squares rather than the primary L2-norm helper; all counts, flags and tolerances pass. This is a second implementation by this worker, not an external independent review.

`PLAN-FREEZE.json`, `EXECUTION-FREEZE.json`, `candidate.patch`, `RUN.json`, `SUMMARY.json`, baseline/source/saved-array audits and final file pins preserve the experiment. Sources, libraries, inputs and references were pinned before outputs and rechecked unchanged after execution. No reference plugin loads, new captures, production/index edits, commits, pushes, merges, hardware access, installation or app restart occurred. All224 cached cases are seen development data, and no fresh, vendor-exact, audible or sonic identity claim is made. Licensed audio, dense arrays, libraries and source archives remain private.
