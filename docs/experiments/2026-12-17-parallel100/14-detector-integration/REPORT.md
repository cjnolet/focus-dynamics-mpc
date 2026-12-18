# Causal detector integration experiments E066–E070

**All five fixed models are rejected.** E068 passes the eight-stream screening panel and completes all224 seen-development streams, but adds one unexpected ceiling sample in `guard-auto-hard-r088200` (3,622→3,623 under both thresholds). It has no strict-pass losses or material waveform regressions; the clipping-count gate still fails. No source is promoted.

All five use the exact E056 shelf state policy and current-main analysis/profile/curve/topology. The detector branch remains `abs(current)>old envelope`; only the causal ODE integration/forcing quadrature changes. Each uses the original represented attack/release coefficient, with `r=-log1p(-c)` rather than fitted time constants. E056 remains research, not an accepted production baseline.

| ID | Fixed hypothesis | Full / named records | Strict losses | Material originals + prefix aliases | Disposition |
|---|---|---:|---:|---:|---|
|E066|Exact exponential first-order-hold of rectified endpoints|8 / 511|0|13 + 2|Reject|
|E067|Trapezoidal discretization of causal envelope ODE|8 / 511|0|13 + 2|Reject|
|E068|Backward-Euler discretization of causal envelope ODE|224 / 4259|0|0 + 0|Reject|
|E069|Exact exponential integration of rectified signed FOH|8 / 511|1|392 + 2|Reject|
|E070|Signed midpoint quadrature of causal forcing|8 / 511|1|403 + 2|Reject|

Material counts preserve aliases. Each model scores the same two supplemental physical prefixes against both main and E056; the table counts only comparisons against main. Complete failed-record data and both clipping conventions remain in each `RUN.json` and the summary.

E066 and E067 worsen cold first480 relative RMS from .036800200075 to approximately .04346889 and raise case08 clipping1,273→1,383. E069 and E070 also lose a strict pass, with case08 clipping1,437 and1,462 respectively (E070 legacy.99 count1,461). Signed midpoint E070 raises eight-case relative-RMS mean above main. All still remove q2’s101,302 unexpected clipped samples through the shared shelf correction.

E068 slightly improves cold first480 relative RMS to .036790673806. All eight required nested means pass on224; all224 absolute RMS .0226164956791→.00844704849792 and relative RMS .566956909215→.102945709025. Versus E056, the much smaller changes are absolute RMS .00845167117030→.00844704849792 and relative RMS .103021344426→.102945709025. These aggregate improvements do not waive its extra clipped sample.

Every fixed model completes both original11-second no-QuickMatch stationary streams; observed future/recent wet power ratios remain about1.0051 and .999608. Instrumented observer audio is bit exact to each uninstrumented candidate. This checks the burst mechanism and does not establish improved QuickMatch behavior.

Engineering passes normally and under ASan/UBSan:700 scalar integration rows match an independent70-digit Decimal implementation (maximum absolute error≤5.56e-16),2,621,440 dynamic detector samples per model/build stay finite and nonnegative,72 block-partition comparisons,72 reset replays and24 onset checks per model/build pass. The unchanged E056 shelf’s existing static/domain/switching/semantics evidence is reused by exact header identity and pinned; it is not recounted as newly run engineering.

Coverage is256 full canonical streams and6,303 original named records across five models, plus10 supplemental prefix aliases and10 no-QuickMatch streams. Each starts from a fresh core and original raw128/event boundaries; raw37 matches exactly. Tested input-relative signal onset and API latency remain0. Detector forcing history is causal state; there is no audio FIFO, extra priming, alignment or gain/time/phase fit.

A separate same-worker saved-array audit recomputed19,717 metric records across768 model arrays, preserving zero-reference/undefined flags, all projected windows and both ceiling counts. Maximum scalar rounding delta 7.97e-11; this is not an independent worker or fresh-reference acceptance.

The original freeze accidentally pinned its still-open stdout. This was caught before test output, and is retained with the additive `EXECUTION-FREEZE.json` that pins the closed log and runner; no model/data/gate changed. All tests then completed without execution errors. The constant-forcing microbenchmark is optimizer-dependent (E070 optimized away) and establishes no runtime or MPC CPU result.

Only isolated research sources changed. The source-only archive preserves the387-parameter wrapper,15 persistent controls, FreqHeads/FQsg, four programs, statev2/8,944bytes and version505. No actual native/ARM/state/UI acceptance, Waves load, hardware action, production/Git/index edit, listening/ABX or audible-identity claim occurred. Patches and scalar reports may be published after root review; raw reference/input/output media, dense vectors, binaries and SDK code remain local.
