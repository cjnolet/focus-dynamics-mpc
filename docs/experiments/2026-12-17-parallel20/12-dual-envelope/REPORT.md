# Independent dual-envelope lane12

Result: **REJECTED**. The globally fixed fast and slow absolute-value trackers update independently every sample with unchanged coefficients; their maximum drives the unchanged gain law.

Coverage: 2 full streams + 210 original windows = 212 records of4483. The first required veto stopped further rendering.

Soft96 full ABS RMS improves from0.0490955439878 to0.000121518430025 and unexpected clipping count falls1356→0. The next Hard48 stream has13 material RR regressions at its step2 event. Its first512-sample stereo RR rises0.00348853469→0.00455699252 (delta0.00106845783); this exceeds the fixed0.001 allowance.

Warm4 meanABS target: Unevaluated: failfast stopped before allfour manual streams.

Strict losses: 0; material records: 13; cases with increased unexpected-clipping count: 0. Full arrays and every original window are retained privately in RUN.json/predictions. New clipped locations are descriptive; the veto uses count.

Analytic step/fall, zero-state reset, block partition, reset repeat and zero-onset/latency engineering checks pass. All10 planned baseline full/window metrics were recomputed exactly before candidate output. All frozen pins verified before/after. Aggregate gates are unevaluated when coverage is partial.

Only the isolated dynamics header differs. MPC387/state8944 and production tracked source/index remain unchanged and clean. Setup exception: the initial relative git-archive output briefly created an untracked tar at source root; it was immediately moved into this lane. Before/after checks verify all archived tracked bytes, clean status and unchanged index listing. No reference/plugin loads, fitting, alignment, retuning or device action occurred. This is seen development evidence and establishes no audible identity or promotion.
