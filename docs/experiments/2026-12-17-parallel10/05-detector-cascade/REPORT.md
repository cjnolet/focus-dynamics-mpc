> Root reporting correction: the worker’s “cases with new unexpected ceiling samples: 1” counts newly clipped locations, not increased total samples. There are 146 newly clipped locations in case08, but its total unexpected clipping decreases 1273 → 1198. The 427 material regressions independently reject this candidate. Original worker wording follows for provenance.

# Detector cascade experiment 05

Result: **REJECTED**. Two equal half-tau absolute-envelope stages were tested as one globally fixed candidate.

Coverage: 13 full streams + 630 original named windows = 643 records, of planned224/4259/4483. All13 necessary streams completed. Remaining expensive224 stopped under the frozen veto rule.

Designated warm4 mean absolute RMS: 0.0124827656039 to 0.00217550849869; decrease 0.0103072571052, required at least1e-6; pass=True.

Strict losses: 0; material regressions: 427; cases with new unexpected ceiling samples: 1. All failure details, raw float32 arrays and metrics are retained in REPORT.json/predictions.

Currentmain baseline metrics matched exactly before candidate output. All source/library/data pins verified before and after. Only private dynamics.hpp changed; production eight headers, MPC wrapper, references and hardware untouched. No retuning, reference queries, alignment or fitted gain/delay. All224 are seen development; this is no fresh or audible acceptance claim.

The primary improvement is uneven: Hard48, Soft48, and Hard96 full ABS errors increase; Soft96 improves from0.04909554399 to0.001862141488. Allfour historical warm-amplitude cases regress materially. ColdSoft44.1 adds26 material records. q2 improves substantially but does not override these vetoes.

Required anchor windows and all saved-array metrics were rescored exactly in EXECUTION-AND-REVIEW.json. All actual API latency readbacks are0. Engineering promotion tests were skipped after rejection.

Execution record: an initial short command timeout saved no array; the next run exposed an optional window.frame reporting bug. The original runner/logs/firstarray were retained. REPORTING-CORRECTION-FREEZE.json seals an additive metadata-only correction made before viewing candidate numeric results. The repeated first array matches the preserved array bit for bit. No model, coefficient, gate or case changes followed results.
