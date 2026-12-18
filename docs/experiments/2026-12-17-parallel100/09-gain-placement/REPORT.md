# Five compression gain-placement experiments: E041–E045

All five exact models completed and are rejected. None improves on the E016 research foundation across the limited panel; none qualifies for conditional full224, D01/D06, fresh-reference or actual387/native review. The fixed models and all gates were sealed before scientific outputs in PLAN-FREEZE.json. E016 remains unaccepted.

| Model | Placement | Main strict losses | Main material records* | case08 clips | All8 RR | E016 all8 RR |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| E041 | Top-band gain before cascade | 1 | 3 | 1276 | 0.058962176 | 0.058940013 |
| E042 | Top-band square-root split before/after cascade | 0 | 3 | 1275 | 0.058950066 | 0.058940013 |
| E043 | Per-SOS r numerator; global actual-root compensation | 0 | 134 | 1338 | 0.060490409 | 0.058940013 |
| E044 | Per-SOS r-squared numerator; per-edge inverse-sixth compensation | 0 | 165 | 1392 | 0.061785297 | 0.058940013 |
| E045 | Per-SOS r numerator; per-edge inverse-cube compensation | 0 | 130 | 1325 | 0.059969268 | 0.058940013 |

*Includes preserved named and supplemental aliases, not independent errors. E041/E042 have two original aliases plus the supplemental duplicate of the same case08 first480 interval. Main case08 clips=1273; E016=1274. The two clip-count conventions count the same increased case, not two independent cases.

E041/E042 slightly improve q2 versus E016 (about0.187%/0.097% lower absolute residual) while worsening startup and aggregate means. E041 also loses a prior strict three-sample normalized-SIDE record at an Auto/Manual48k transition: RR3.0544e-5→1.02897e-4. E043–E045 produce broader material regressions and substantially more startup clips. Every model keeps q2 unexpected clips at0 versus main101302 and removes the case26 burst, but these large gains were already present in E016. This gain-placement family does not solve the remaining startup blocker.

Each model completed8 full+511 original named records, both supplemental prefix aliases, two complete11s no-QuickMatch26/27 streams with observer/plain uint32 parity, and8 raw37/128 partition checks. Five models are five hypotheses; individual cases and metrics do not inflate the experiment count. All source-relative onsets/API latencies remain0. No alignment, per-case gain fit, reset/priming, resampling, state rescaling, FIFO or intentional delay was added.

All models pass480 time-domain fixed-transfer checks,2925 domain rows,144 finite/exact switching cycles, unity semantics and zero-allocation checks, normal and ASan/UBSan. All528 static full-cascade factorization checks pass. The separately frozen96525 section-frequency checks retain5 failures for E041/E042,39 for E043/E045 and1561 for E044; engineering eligibility remains false. The finite-cycle result does not prove arbitrary coefficient-motion stability.

Original engineering compiler macros used C++ leading-zero literals041..045, interpreted as octal33..37, so test dispatch was wrong. DECIMAL-CORRECTION-FREEZE.json was sealed before additive corrected runs using decimal41..45. Original logs/results/binaries remain; exact production-derived candidate source, CAPI/audio, input data and numeric gates were unchanged. Static/domain tests were unaffected. Corrected engineering summaries supersede only the affected dispatch classification; original sonic RUN.json remains authoritative and its rejected verdict is unchanged.

SOURCE-AUDIT.json confirms five distinct full model pairs and only dynamics.hpp/live_shelf.hpp differ from archived main f0. All other archived sources are exact. The protected387 wrapper and UI were not edited or rebuilt. SAVED-ARRAY-AUDIT.json independently reloads/recomputes all40 candidate streams and2595 full/named metrics exactly. No new Waves calls, production/Git/device edits, native/ARM validation or audibility claim. Baseline224 predictions and current-f0 verification were reused without another baseline render/copy. Dense arrays and binaries remain local.

Scalar results (`SUMMARY.json`; see evidence policy) · Derivation (`DERIVATION.md`; see evidence policy) · Original freeze (`PLAN-FREEZE.json`; see evidence policy) · Correction freeze (`DECIMAL-CORRECTION-FREEZE.json`; see evidence policy) · Source audit (`SOURCE-AUDIT.json`; see evidence policy) · Saved-array audit (`SAVED-ARRAY-AUDIT.json`; see evidence policy)
