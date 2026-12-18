# W084: raw Priority slew before normalization

Verdict: **REJECT_PROSPECTIVE_TEST**; development eligible: false. One frozen candidate, no fit, sweep or fallback.

The unchanged raw Bell/shelf Priority dB shape moves by at most1800/rate dB per sample. Current Tilt is instantaneous. The original float combined-energy/tilt-reference/global normalization is recomputed from current raw Priority only during travel; the original float endpoint path is exact when settled. First initialization and discrete shape/enable changes snap. No queue or audio FIFO. This differs from prior whole normalized-curve transport; the original W073/W076/W077/W078/W080/W081 rejections remain intact.

Measured 24 full streams, 992 original named records and 2 supplemental aliases on the identical W07324 panel. Strict losses: 4; material records: 0; clipping count increases: 0. Primary3 ABS 0.000749271414622→0.00071163385876, RR 0.0647432662931→0.0616613011306, peak 0.0405029524118→0.0405029524118. >=1% ABS/RR with nonincreasing peak: true; panel regression gates: false.

Minimal engineering passes at six rates: original raw targets, first/discrete snaps, exact endpoint, independent normalization and signed-slope/closed-form checks under frozen distinct numeric budgets, domain/reset/empty/API0/impulse onset17. 36 static and 18 Tilt-only baseline streams are bit-exact; 18 variable-block and 12 reset comparisons are exact. All24 saved current-baseline arrays/scalars reproduce exactly. Raw Priority state starts moving on event sample0; causal control settling is separate from signal latency.

Full248 and extended native387/ARM/state/UI/CPU/fresh checks conditional and skipped after panel rejection. Candidate audio was discarded casewise. No Waves loads, reference calls, production/worktree/Git/device/source changes or new audio arrays. This is nominal CAPI cached-development evidence; fresh/native387/ARM/state/UI/hardware/listening/sonic identity acceptance is not claimed. The patch is a research hunk against E056; root must preserve newer main QuickMatch and387-wrapper code during any integration.
