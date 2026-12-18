# W047 — constrained ripple-filter strength

**REJECT_PROSPECTIVE_TEST**. The single fixed 17-point calibration selects alpha=0.625 (trial 10) as the earliest feasible objective minimum. Training full-relative-MSE objective changes 0.117608969132 to 0.11434442795 (2.775759% lower). This is one experiment, not17workers.

The global model scales W045's energy postfilter time constant to `tau=alpha/(2*pi*bandcenter)`. For alpha>0, `c=1-exp(-2*pi*f/(sr*alpha))`, followed by `z+=(energy-z)*c`; only hard/soft/reciprocal gain-law energy terms use z. The original asymmetric raw energy update and getter remain unchanged. Alpha0 is the exact original E056 source/library with an explicit original path; alpha1 is the exact W045 source/library. The other seven headers, transport, controls, UI, state and native wrapper are unchanged. There is no audio FIFO, control staging, post-gain smoother or new process allocation.

Before scientific outputs, the complete grid alpha=j/16 for j0..16, six training streams, objective, constraints, reserved17, target, code/binaries/data pins and extension policy were frozen. Training uses W025's original four streams plus Hard88.2 onset and case08 strong-limiting/Mix/Output. Each trial is infeasible if any original training strict/material/clipping/primary-mean gate fails. Selection uses the earliest feasible objective argmin; no retune, refinement or heldout fallback occurred.

| Trial | Alpha | Equal-case full relative MSE | Feasible | Material records |
| --- | --- | --- | --- | --- |
| 0 | 0.0 | 0.117608969132 | True | 0 |
| 1 | 0.0625 | 0.117453797133 | False | 3 |
| 2 | 0.125 | 0.117205229515 | False | 3 |
| 3 | 0.1875 | 0.116899798576 | False | 3 |
| 4 | 0.25 | 0.116557380721 | False | 3 |
| 5 | 0.3125 | 0.116194289161 | False | 3 |
| 6 | 0.375 | 0.115821721385 | False | 3 |
| 7 | 0.4375 | 0.115446526378 | False | 3 |
| 8 | 0.5 | 0.115074570786 | False | 3 |
| 9 | 0.5625 | 0.114708389901 | False | 3 |
| 10 | 0.625 | 0.11434442795 | True | 0 |
| 11 | 0.6875 | 0.113988071616 | False | 3 |
| 12 | 0.75 | 0.113633911094 | False | 3 |
| 13 | 0.8125 | 0.113284043711 | False | 3 |
| 14 | 0.875 | 0.112936464889 | False | 3 |
| 15 | 0.9375 | 0.112763409251 | False | 5 |
| 16 | 1.0 | 0.11224854209 | False | 5 |

Reserved fast44.1/96 means ABS 0.0215769641292 → 0.0211147590155, RR 0.319942007549 → 0.313088456712, peak 0.24241784215 → 0.23875400424. Target passes: True.

Final scientific coverage: {'full': 17, 'original_named': 625, 'supplemental_prefix_aliases': 1}. Strict losses 0, material records 2, increased clipping counts 0. Regression gates pass: False. All original failures/aliases remain in scalar JSON.

Full248 evaluated: False. Full engineering evaluated: False; all pass: None. Development eligible: False. True acceptance: false. Conditional work was performed only after the exact selected candidate was frozen and the prospective panel/target qualified; otherwise it remains untested.

Minimal engineering passed for all17 strengths at8/44.1/48/88.2/96/192kHz before training: independent expm1 coefficient and affine recurrence checks, finite convex/nonnegative domain, unchanged raw getter, direct original gain-law/float-cast checks, zero reset and neutral/active impulse/API0. Alpha0's original source/library and six-rate procedural CAPI outputs are bit-exact; alpha1 reuses W045 exactly. These checks measure input/output first nonzero sample17 and API0, independently of the causal envelope's attenuation timing. They do not establish native or hardware roundtrip latency.

The same-worker scalar/source audit independently reconstructs every saved strict/material/clipping decision, full-relative-MSE objective and feasible argmin, with math.fsum primary means (maximum difference 5.55112e-17). It retains 152 positive-delta and 12 zero-reference validation records, and checks all original denominator/undefined metadata. This audit is not a second reviewer or an independent waveform rerender.

One case at a time was rendered in memory and discarded after scalar scoring. No audio/dense-array files, new reference calls, Waves loads, Git actions, production/worktree edits, deployment or device actions occurred. Cached data is seen development; fresh references, actual387/native/ARM/state/UI, hardwareCPU and listening acceptance remain separate. Aggregate gains do not establish audible identity or vendor architecture. Plan SHA256 `7c6f9a64b5c77e00f2a209d0521d7ac9eee905af02b82f6507e402eceed1cb60`. `RESULT.json`, per-trial training JSON and reserved/full scalar reports retain the complete result. Final pins are sealed after run writers close.
