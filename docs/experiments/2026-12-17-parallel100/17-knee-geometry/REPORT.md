# Endpoint-preserving Knee geometry experiments E081–E085

All five fixed models are **rejected**. No production, Git, device or installed plugin changed.

Each starts from current main plus the exact E056 shelf state policy. Only the memoryless map from the existing smoothed Knee state to band gain changes. Exact Hard/Soft endpoint arithmetic, control poles, Threshold/profile/detector states, output routing and387-parameter native source remain. The previously rejected geometric/log-gain law was deliberately excluded as a repeated idea.

| Experiment | Map | Full/named coverage | Main strict losses | Main material records | Main clipping records |
|---|---|---:|---:|---:|---:|
| E081 | Harmonic gain interpolation | 14/745 | 0 | 146 | 0 |
| E082 | Equal-power gain interpolation | 14/745 | 0 | 44 | 0 |
| E083 | Generalized soft maximum in detector domain | 224/4259 | 3 | 142 | 4 |
| E084 | Cubic minimum-slope Knee trajectory | 14/745 | 0 | 126 | 0 |
| E085 | Half-cosine Knee crossfade | 14/745 | 0 | 138 | 0 |

E083 generalized detector soft maximum passed the complete14-case panel and therefore received the predeclared224-case extension. Its all224 mean ABS falls from E056's0.0084516711703 to0.00825256241023, RR from0.103021344426 to0.100755275882, and peak from0.0982865855865 to0.0967312099647. These mean gains do not override its failures.

Its three strict-loss records overlap one physical Hard-transition interval in `soft-neutral-nyquist-a0500-r48000`, starting at frame912000. For the complete final segment[912000,960000), RR rises from3.36054e-5 to0.00227657 and peak from3.08082e-6 to0.000264033. Original segment, post5ms and post200ms aliases remain separately recorded. Unexpected clipping rises4292→4345 in `fresh-knee09-limiting-mixed-guard-r96000` and3622→3637 in `guard-auto-hard-r088200`; each is retained under both threshold conventions, giving four convention records across two cases.

E081, E082, E084 and E085 finish all14 fixed cases despite their material failures; none qualifies for224. E082 improves panel means relative to E056, but44 material records still reject it. The other maps also add material Knee/near-unity regressions. All142/146/44/126/138 failed records, positive deltas, original window projections, zero/undefined flags and clipping counts remain in the per-experiment localRUN files.

All five retain E056's q2 clipping removal and cold480 result: RR0.0368002000750→0.0368002000483 with unchanged peak0.273612357676. Both11-second no-Quick-Match traces per model retain candidate future/recent wet-power ratios1.00510496559 and0.999607718571; the first main trace had47.151843×. These inherited gains do not establish a correct Knee model or a vendor architecture.

The five-model plan/source/library/data/gate freeze precedes every test output. Each model passes1,232 curve rows,224 endpoint bit comparisons per build and an independent70-digit Decimal equation oracle; maximum oracle error is6.66e-16. Normal and ASan/UBSan runs pass the full core checks, including72 variable-block comparisons,72 resets and24 onset checks per build at44.1/48/96/192kHz. All70 raw37-versus128 panel renders are bit exact. API latency remains0; detector/filter/control timing was not fitted as delay. Exact E056 shelf engineering is reused with attribution, not recounted.

A separate same-worker saved-array audit recomputes22,597 metric records and90,388 exact flags from840 three-model array checks, using sum-of-squares arithmetic rather than the runner's norm ratio. It passes the mixed tolerance recorded in the auditor; maximum scalar delta is7.96944732429e-11. This is a distinct implementation, not an independent worker review.

Total coverage is280 primary full streams,7,239 original named records,10 physical prefix aliases(20 main/E056 comparison records),10 no-Quick-Match streams and70 panel partition rerenders. All five are explicit new analytic hypotheses, not case counts or reused geometric results. No coefficient/tau sweep, fitted gain/time/phase, alignment, resampling, extra reset, hidden priming or fallback occurred. All source/model/data pins recheck unchanged. There were no scientific execution or reporting corrections in this lane.

No new reference calls, fresh candidate acceptance, native/ARM integration, hardware testing, CPU acceptance or listening was performed. Raw reference/input/output arrays, binaries, observer telemetry and SDK paths stay private; only sanitized scalar results and own source patches are suitable for publication.

See `DERIVATION.md`, `PLAN-FREEZE.json`, per-E plans/models/patches, `SUMMARY.json`, `SAVED-ARRAY-AUDIT.json` and the final sealed file manifest.
