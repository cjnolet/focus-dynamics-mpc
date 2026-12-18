# W080 constrained global amplitude-slew calibration

Verdict: **REJECT_NO_FEASIBLE_TRAINING_ALPHA**. One predeclared calibration experiment, 17 finite trials plus an exact E056 instantaneous control. Development eligibility: false; no production acceptance.

The model is exactly W078 with one global rate multiplier `alpha=2^(-2+k/4)`, k=0..16. Every band/control/case uses that same rate; original target construction, first-target snap and exact float endpoints remain unchanged. W078's rejection remains intact. PLAN-FREEZE.json (`PLAN-FREEZE.json`; private evidence) froze source, libraries, all data, optimizer, 24 training cases, three targets, and 224 reserved candidate cases before outputs.

The protected optimizer recomputed every training strict/material/clipping gate, >=1% target ABS/RR improvement, nonincreasing target peak, and panel plus all nonempty root-group training-intersection mean gates. It minimized target ABS only among feasible trials; exact ties choose earliest k. Feasible finite rates: 0. Selected: none. No fallback or reserved-output tuning occurred.

| Trial | Alpha | Feasible | Strict losses | Material records | Clip increases | Target ABS |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| k00 | 0.25 | False | 4 | 5 | 0 | 0.000670154019287 |
| k01 | 0.297301779 | False | 4 | 4 | 0 | 0.00067804493249 |
| k02 | 0.353553391 | False | 0 | 4 | 0 | 0.000685416712193 |
| k03 | 0.420448208 | False | 0 | 2 | 0 | 0.000692190965339 |
| k04 | 0.5 | False | 0 | 2 | 0 | 0.000698339537501 |
| k05 | 0.594603558 | False | 0 | 6 | 0 | 0.000703890635389 |
| k06 | 0.707106781 | False | 0 | 2 | 0 | 0.000708851387232 |
| k07 | 0.840896415 | False | 0 | 2 | 0 | 0.000713281568565 |
| k08 | 1 | False | 0 | 1 | 0 | 0.000717205611062 |
| k09 | 1.18920712 | False | 0 | 1 | 0 | 0.00072074386583 |
| k10 | 1.41421356 | False | 0 | 1 | 0 | 0.000723889758492 |
| k11 | 1.68179283 | False | 0 | 1 | 0 | 0.000726956883994 |
| k12 | 2 | False | 0 | 8 | 0 | 0.0007297086962 |
| k13 | 2.37841423 | False | 0 | 14 | 0 | 0.000732336588195 |
| k14 | 2.82842712 | False | 0 | 19 | 0 | 0.000734920189915 |
| k15 | 3.36358566 | False | 0 | 26 | 0 | 0.000737975683105 |
| k16 | 4 | False | 0 | 34 | 0 | 0.000740268630327 |

All 248 instantaneous-control outputs and scalar metadata reproduce frozen E056 exactly; finite alpha1 reproduces all 24 W078 output hashes/scalars exactly. Every finite rate passed six-rate independent Decimal80 rate and operation-count recurrence checks, exact endpoints/reset/first snap, finite domain, no overshoot, mid-ramp retarget and control/audio onset checks; 36 static identities, 18 variable-block and 12 reset comparisons per rate pass. All C++ symbols are hidden and `nm -gU` proves each library exports only its five C ABI functions, preventing interposition false identity. Recurrence error uses a conservative operation-count budget, not a false floating-point exactness demand.

Full248 evaluated: False. Full248 correctly skipped because no finite rate passed all training gates. See RESULT.json (`RESULT.json`; private evidence) for all scalar failures and nested means; they are never waived by an average improvement.

No candidate audio was retained. No Waves, Git, production source, current-main QM code, device or existing data changed. This is cached-development nominal CAPI evidence; fresh/native387/ARM/state/UI/hardware/listening acceptance is not claimed. Any selected patch is against old E056 research only and requires hunk integration into current main by root.

An independent saved-scalar audit implemented the strict/material/clip/target/nested-mean rules without importing the optimizer or common comparison functions and confirmed all 17 feasibility decisions and the no-selection result: OPTIMIZER-INDEPENDENT-AUDIT.json (`OPTIMIZER-INDEPENDENT-AUDIT.json`; private evidence). No best patch exists because no rate qualified; all exact rejected trial patches remain reproduction artifacts (PATCH-STATUS.json (`PATCH-STATUS.json`; private evidence)). The two imported readonly helper pins were recorded additively before finite candidate outputs; original PLAN-FREEZE and all equations/gates remained unchanged.
