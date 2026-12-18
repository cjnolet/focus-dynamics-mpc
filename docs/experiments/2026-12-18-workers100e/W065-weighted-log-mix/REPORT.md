# W065: gain-normalized geometric band Mix

**The one fixed candidate is rejected.** It worsens the prescribed partial-Mix/AutoGain targets and fails strict, material, clipping and panel-mean protections. All 26 frozen streams completed; conditional full248 and extended native/ARM/CPU work were not run. This is a completed scientific rejection, with no production promotion.

The model advances the original gain `g` and Mix/Bypass blend `b` before the shelves on the same sample. It defines `master=(1-b)+b*g`, `w=b*g/master`, and `effectiveBand=float(pow(double(rawBandGain),w))`. The accepted E056 cascade uses the existing float adjacent-band ratios, SixthRoot and effective top-band attenuation; partial Mix outputs `clip(master*wet)`, with no external dry sum. Exact `b==1` uses the original raw gains **and original output arithmetic**, avoiding both `pow` endpoint rounding and changed cancellation. Exact `b==0` gives unity effective gains/master. Raw compression/reduction getters remain unchanged.

This is geometric interpolation in band amplitude, distinct from W064's arithmetic interpolation, W048's temporal log-gain smoother, prior gain-placement changes inside the cascade, Priority/Tilt profile changes, W022's two-realization mixture, and W053/W054's scalar routing hypotheses. W060 motivates a structural test but does not establish this architecture. No coefficient, parameter, timing or case-specific fit/sweep/fallback occurs. The equations, source/library/data hashes, ordered targets and unchanged gates were frozen before scientific outputs.

The panel is default19 plus the two additional Hard/fast rate analogues and five fixed partial-Auto targets: heldout04/06/07 and adjust-Mix48/96. Original raw128 control bounds/windows remain. Coverage is **26 full + 916 original named + 2 supplemental aliases = 944 records**, including 84 baseline strict and 16 zero-reference records. These overlapping records are not independent programs.

| Whole-stream mean | Current E056 | W065 |
| --- | ---: | ---: |
| Five targets ABS | .00254117906634 | .00453039553764 |
| Five targets RR | .0404824463189 | .0614778275351 |
| Five targets peak | .0303376078606 | .0311654224992 |
| Panel ABS | .0276254624334 | .0335012940194 |
| Panel RR | .114016989103 | .132788438338 |
| Panel peak | .359297558486 | .360309559852 |

The required ≥1% target ABS/RR improvement and nonincreasing peak all fail. Three strict records are lost, all consecutive Bypass-step segments; their candidate RR is .03859–.04425 versus baseline .00000164–.00004444. There are **163 material records** (162 original and one supplemental alias) across nine cases. Unexpected clipped channel samples increase in two cases: Hard88.2k guard **3622→3924**, reset08 **1273→1846**. Both .989999 and legacy .99 conventions agree; four convention rows represent two cases. All 241 records with any positive metric delta remain in the scalar case reports.

Canonical q2 actually requests **Mix63**, so it is a partial-Mix test here. It remains clip-free but RR worsens **.220600723414→.359259804243**. The original plan's engineering shorthand “fullwet including q2” was mistaken; `COVERAGE-NOTE.json` preserves the correction without changing any model, output, gate or verdict. Full-wet identity was instead established on 24 synthetic rate/Auto/Knee programs and all 13 genuinely full-wet original panel streams, uint32-exact.

Minimal engineering passes at 8/44.1/48/88.2/96/192kHz: 393216 unchanged raw-gain/getter checks, 49152 unchanged control-recurrence checks, 49152 exact process reconstructions, 393438 finite/positive-domain checks, 197 endpoint/reset checks and 210 geometric `exp(log)` cross-checks (max difference 1.11e-16). Eighteen impulse cases have source-relative onset17/17 and API latency0. Twelve block1/37-vs128 comparisons and six reset/fresh comparisons are bit-exact. All 26 current baseline streams reproduce retained E056 uint32 samples and scalar metadata exactly before scoring. These checks do not prove arbitrary LTV stability or native/MPC behavior.

`SCALAR-AND-SOURCE-AUDIT.json` independently rechecks all 944 scalar gate decisions and clipping counts using standard-library arithmetic; `math.fsum` means differ by at most 2.78e-17. It is a same-worker scalar/source audit, not a second DSP/reference implementation. Only lane-local `dynamics.hpp` differs; eight other copied source files remain exact. The frozen runner called a nonexistent Python reset convenience method; a separately frozen setup-only runner uses the existing typed C reset export. The original runner and plan remain preserved; no model or numerical gate changed.

No full output corpus or candidate audio file was saved: casewise in-memory arrays were discarded. No Waves load, capture, shared-source/Git/production/UI/device/install action occurred. The model has 16 `pow` calls per partial-Mix sample and stack-local effective gains; no new persistent state, allocation, FIFO or latency is added. MPC CPU, fresh/native387/state/UI compatibility, listening and sonic identity are untested. Main QuickMatch's counterfactual bank still assumes old routing and must not receive this rejected patch automatically.
