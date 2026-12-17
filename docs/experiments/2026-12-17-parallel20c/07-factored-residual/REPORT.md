# Factored natural residual shelf coefficients

**Rejected after the complete fixed eight-case panel.** Numerical checks pass, but cold startup worsens, unexpected clipping increases in one stream, and four near-unity records lose strict status. No source promotion qualifies.

This candidate uses a private source-only archive of exact main `6212b59bd669743029914eb69af36bc1afd84c98`. Only `include/focus/live_shelf.hpp` differs. It is a new numerical coefficient evaluation, **not a new exact-arithmetic state realization**: natural residual `e=y−x` and its histories are the same as prior subtractive NoID. For zero `z`, pole `p=z*ratio`, damping `k` and denominator `D=1+pk+p²`, define `d=z−p`, `s=z+p`, `d2=d*s`. Coefficients are `c0=(d*k+d2)/D`, `c1=2*d2/D`, `c2=(−d*k+d2)/D`. The process computes `e=c0*x+c1*x1+c2*x2−a1*e1−a2*e2`, returns `x+e`, and always advances input/residual histories. There is no unity branch, clearing, state transport or audio FIFO.

The identities `c0=b0−1`, `c1=b1−a1`, `c2=b2−a2` prove fixed-transfer equivalence in exact arithmetic. Factoring avoids subtracting nearly equal normalized biquad coefficients near unity. At a unity ratio, numerator coefficients are exactly zero while existing residual state continues to decay. Compared with main, both the residual state semantics and coefficient arithmetic change; the large q2 gain cannot be attributed to factoring alone. The earlier subtractive residual’s rejection remains unchanged.

The prospective freeze precedes every candidate output and fixes one model, data, order and gates. All480 fixed-transfer section/cascade rows pass normally and under ASan+UBSan: maximum error2.06902939226e-10, versus `1e−8+1e−8*referencePeak`; maximum fraction of tolerance0.0032345347. Reset repetitions are bit exact and input-relative onsets unchanged. All2925 supported/wider-domain coefficient checks pass finiteness and fixed-pole Schur stability. This is not a claim of stability under arbitrary modulation. Exact Python `Fraction` arithmetic on stored binary64 `z,p,k` verifies all three coefficients: maximum normalized absolute error4.01087116738e-16, old subtractive maximum5.87338176022e-16; the gate was1e−14. These are rational checks, not claims of extended `long double` precision.

All eight normative b95 baseline rerenders are uint32 exact to `CURRENTMAIN224-PREDICTIONS.json → predictions`, and their original full/named metrics independently reproduce saved canonical scalars before candidate audio. All8 full +511 original named records are retained, plus two supplemental prefix aliases. Fresh instances, raw128 calls and original control boundaries/windows/projections remain unchanged. No alignment, gain/time/phase fit, resampling, priming or clipped-sample omission occurred.

| Full stream | Main ABS | Factored residual ABS | Unexpected clipping count |
| --- | ---: | ---: | ---: |
| speed-dev-soft-combined-r96000-q2p0 | 0.66747474141 | 0.012125604988 | 101302→0 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.10663828074 | 0.10665320124 | 1273→1274 |
| guard-cold-soft-r044100 | 0.0010575255903 | 0.0010575255022 | 0→0 |
| auto-active-soft-manual-r096000 | 0.049095543988 | 0.0001215132118 | 1356→0 |
| auto-active-hard-manual-r048000 | 0.00038357219084 | 0.00038357218848 | 0→0 |
| auto-active-soft-manual-r048000 | 0.00037244231949 | 0.00037244232193 | 0→0 |
| auto-active-hard-manual-r096000 | 7.9503917303e-05 | 7.950391799e-05 | 0→0 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.00060622084917 | 0.00060624877064 | 0→0 |

q2 ABS falls98.183361% and unexpected clipping falls101302→0. The case08 first480 RR worsens0.036800200075→0.0436329334904; peak error0.273612357676→0.303013131022. Case08 clipping increases1273→1274 under both retained threshold conventions. The near-unity Priority event loses four strict records; its first5ms RR grows3.23388e−6→.00120905 and peak error4.32134e−7→.000476591.

There are three original material records: two aliases of the same case08 first480 interval and one near-unity5ms event. The additional case08 prefix repeats that failure, yielding four retained material entries in `RUN.json`; it is not a new independent case. The four strict losses likewise overlap one near-unity event. Both all8/excludingq2 means improve, but averages do not waive any failure. The remaining216 streams and all required nested full224 means are unevaluated.

All8 raw37/raw128 comparisons are bit exact; all16 channel input-relative onsets remain zero, and all API latency readings remain zero. Filter/detector timing is distinct from audio delay. An additive independent saved-array audit recomputes1042 metric records across both models, including the prefix aliases, with maximum scalar delta0. All original zero-reference/undefined-RR flags and clipping counts remain.

Source-archive parity confirms all other extracted source files unchanged, including MPC387 ordered IDs,15 persistent controls,4 programs,UIDFQsg,statev2/8944bytes,FreqHeads and version source. Native/ARM/UI/state runtime, CPU and hardware were not tested. No Waves load, new capture, device action, plugin install, production checkout/index or remote changed. All evidence is previously seen development data; no audible identity or fresh acceptance is claimed.

The initial source archive requested absent `cmake` and failed before extraction/build/test. The original setup script and error note remain; a path-only correction selected existing exact-commit paths. No numerical rules or candidate were changed after outputs. `PLAN-FREEZE.json`, `BUILD.json`, `ENGINEERING-SUMMARY.json`, `RUN.json`, `SUMMARY.json`, `candidate.patch`, `SOURCE-PARITY-AUDIT.json`, `SAVED-ARRAY-AUDIT.json` and final pins retain provenance. Raw arrays, binaries and source archive remain private.
