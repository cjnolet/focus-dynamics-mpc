# Analytic analysis normalization: E076–E080

**All five fixed candidates rejected.** Each preserves the E056 burst correction but introduces original strict, startup/material or clipping-count regressions. None qualifies for the full 224-case extension or source promotion.

| Experiment | Analytic criterion | Strict losses | Original material records | Supplemental material aliases | Case08 unexpected clips |
| --- | --- | ---: | ---: | ---: | ---: |
| E076 | Physical center unit response | 1 | 157 | 0 | 1273 → 1339 |
| E077 | Ideal-band white-noise energy calibration | 1 | 80 | 0 | 1273 → 1412 |
| E078 | Squared-overlap partition at physical center | 1 | 166 | 0 | 1273 → 1422 |
| E079 | Power-weighted geometric detector frequency | 0 | 2 | 1 | 1273 → 1321 |
| E080 | Instantaneous whole-bank energy projection | 1 | 184 | 2 | 1273 → 1646 |

E076 uses unit response at the declared physical center; E077 matches ideal-band white-noise energy; E078 compensates squared filter overlap at physical centers; E079 uses the power-weighted geometric frequency centroid in the existing frequency-dependent time law; E080 projects the whole detector vector onto instantaneous MID energy. These are five predeclared analytic objectives, not a coefficient or tau sweep. Exact equations and novelty distinctions are in DERIVATION.md (`DERIVATION.md`; see evidence policy).

E079 retains original strict matches and is the closest of this family to preserving the existing record gates, but its first 480 startup samples worsen RR .0368002001 → .0436123052 and peak .273612358 → .302922234. Its two original aliases and one supplemental alias describe the same physical 5 ms interval. Its 48 additional clipped channel samples also reject it. E076/E077/E078/E080 each lose the original Hard 48 kHz three-sample normalized SIDE match at an Auto/Manual transition. Aggregate improvements versus main inherit the much larger E056 improvement and do not waive these losses.

Each model completed 8 full and 511 original named records, two physical startup aliases, two complete 11 s streams without Quick Match, and 8 raw 37/128-frame comparisons. The latter are bit-exact. All models retain q2 unexpected clipping at 0 versus 101,302 in main. Every original window/projection/zero-energy flag and both .989999/.99 clipping conventions remain in the per-model RUN.json. No extra reset, priming, fitted gain/time/phase, resampling, sample removal or audio delay was used. Onsets/API latency remain 0 in the engineering protocol.

Engineering passes normally and under ASan/UBSan: 112 normalization/domain rows per build, 560 independent response comparisons and 336 normalization comparisons per model. The independent oracle reconstructs analog filter polynomials and uses adaptive QUADPACK integration, while the candidate evaluates stored SVF state matrices and fixed 64-point Gauss-Legendre integration. Whole-core tests include 72 partition comparisons, 72 reset repeats and 24 onset checks per model/build. Exact E056 shelf static/domain/switching evidence is reused by pinned header identity and is not recounted as newly executed.

The separate saved-array audit rescored 7825 metric records over 120 model/baseline array loads, preserving all flags and clipping counts. Maximum scalar roundoff difference is 5.855e-12. Every frozen source/library/data pin rechecks unchanged.

FreqHeads, FQsg, 387 ordered IDs, 15 persistent controls, four programs, state v2/8944 bytes and version 505 source are unchanged. No Waves load, Git mutation, production edit or device action occurred. Full 224-case/fresh/native/ARM/state/UI/hardware/CPU/listening acceptance was not earned. Raw audio, dense arrays, binaries and source archives remain local; own rejected patches and scalar reports are research artifacts.

Machine-readable results (`SUMMARY.json`; see evidence policy) · prospective freeze (`PLAN-FREEZE.json`; see evidence policy) · saved-array audit (`SAVED-ARRAY-AUDIT.json`; see evidence policy)
