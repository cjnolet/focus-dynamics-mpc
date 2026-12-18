# W033 — capped low-frequency envelope time

The single fixed candidate is **REJECT_PROSPECTIVE_TEST**. Development eligible: **False**. No promotion or true acceptance claim is made.

Only timeFactor preparation changes to min(M,max(1,pow(500/f,1.5))), with M the original float sqrt(500/frequency[0]) from the unchanged16-band grid. The cap is analytic and uncalibrated; one candidate was evaluated, with no alternate caps or sweeps. All other current E056 headers/controls/Speed interpolation remain exact. The original LP0 and all f>=500Hz coefficient tables are bit-exact. No FIFO, new state or latency was added.

The fixed21-stream panel retains 21 full, 827 original named and 2 supplemental alias records. Three Hard/fast rate analogues yield mean ABS/RR improvements of 3.063942%/3.063942% and mean peak improvement 2.180467%. Primary target passes=True. These are three rate analogues of one program, not independent program samples.

Protection gates pass=False: **0 strict losses, 41 material records, 2 clipping-count convention entries**. All 200 positive-delta records are retained. Panel means and q2 protections remain in RESULT.json; averages do not waive individual failures. Full248 evaluated=False. Advanced block/reset/sanitizer engineering evaluated=False because it was prospectively conditional on science qualification.

Minimal C++ engineering passes across six sample rates: coefficient domain/finite checks, exact LP0 and high-band coefficients, neutral input-relative onset/API0. AUDIT.json independently rechecks saved scalar gates/metadata/means and the single-assignment source delta; this is a same-worker audit, not an independent capture. W030-DIAGNOSTIC-COMPARISON.json compares pinned beta1.5 scalar means on identical shared19/shared2 cases only. The W033 baseline remains current E056 throughout; no W032 results were consulted.

No Waves/reference load, production/wrapper/Git/device edit or audio-array file occurred. Outputs were processed one case at a time in memory and discarded after scoring. Fresh reference, actual387/native/ARM/state/UI, hardware CPU and listening acceptance remain untested. PLAN-FREEZE.json seals equations/source/library/order/gates before outputs; FINAL-PINS.json seals this lane after writers close.
