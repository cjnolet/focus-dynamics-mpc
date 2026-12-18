# W049: independent EMA numerical-bound study

The fixed absolute `1e-12` reducer agreement check can fail for correct binary64 arithmetic. This explains W046's 16 high-level DC validation flags; it does **not** accept W046's DSP or rewrite its frozen result.

All 132 procedural streams and 1,584 checkpoints pass bounds derived before scientific output. All 33 deliberately incorrect coefficient/index controls fail the same bounds. Coverage spans 8,000–192,000 Hz, block sizes 37/128/512, two constant powers, a step program, and an impulse. No FOCUS, Waves, or audio renderer was called.

| Check | Result |
|---|---:|
| Largest correct raw-vs-closed difference | `3.2001068461795512e-12` |
| Largest raw recurrence error against Decimal90 | `3.1973500889629234e-12` |
| Largest block-closed error against Decimal90 | `2.1762251317146558e-13` |
| Largest raw error / derived raw bound | `0.645615` |
| Largest closed error / derived closed bound | `0.018060` |
| Incorrect alpha or missing/extra-update controls detected | 33 / 33 |
| Saved W046 input-DC scalar errors within raw bound | 64 / 64 |
| Original W046 failed flags preserved | 16 |

`INDEPENDENT-AUDIT.json` additionally certifies 1,444,608 actual NumPy coefficient evaluations, exercising every descending vector length 1–512 and scalar-tail position at all eleven rates. Every coefficient lies inside the predeclared `8u` relative bound. The audit uses Decimal110 and separately checks each of the 64 saved W046 raw-input errors.

## Why the fixed cutoff fails

Write `a = 1 - exp(-1/(rate*0.300))`, let `u = 2^-53`, and treat the resulting binary64 `a` as the exact shared coefficient. Both reducers use that same coefficient. At high sample rates the filter's state forgets arithmetic errors slowly: the roundoff floor is proportional to `u/a`.

For nonnegative powers `p <= P`, the implemented recurrence is three rounded operations: subtract, multiply, add. Define `gamma(k) = ku/(1-ku)`. If `p,s <= S`, one update's local absolute error is bounded by

`d*S`, where `d = u + (1+u)*gamma(2)*a`.

This follows by combining the first two operations' relative error and then bounding the final addition. Since the exact update is the convex combination `(1-a)*s+a*p`, the invariant

`S = P/(1-d/a)`

bounds the implemented state. Nonnegativity is preserved here because all coefficients satisfy `a*(1+u)^2 < 1`. Starting from zero, the accumulated raw error after N updates is at most

`Eraw(N) = (d/a)*S*(1-(1-a)^N)`.

This bound depends only on coefficient, power ceiling, and duration, never on an observed matching residual. Decimal arithmetic calculates it without binary64 cancellation. The finite-precision Decimal reference error is covered by a separate `1e-70` absolute guard.

For the block reducer, each power coefficient is independently certified within `8u`; `q=1-a` is exact in the tested range by Sterbenz subtraction. A nonnegative weighted dot product of n powers plus the previous state has a conservative relative local budget `D_n = gamma(2n+16)`, including coefficient evaluation and multiplication/addition. The state invariant is the maximum, over allowed n, of

`Sclosed(n) = (1+D_n)*(1-q^n)*P / (1-(1+D_n)*q^n)`.

For each actual block, the closed reducer error obeys

`Eclosed_next <= q^n*Eclosed_previous + D_n*Sclosed`.

The sum of the raw and closed bounds gives their comparison budget. All operations tested remain normal and finite; no overflow, underflow, resampling, gain fitting, alignment, or discarded samples enter this study.

The coefficient's physical-time evaluation is checked separately against Decimal90 `1-exp(-1/(rate*0.300))`, inside the prospectively fixed absolute `4u` certificate. That quantization is shared by both reducers, so it does not belong in their disagreement budget. A conservative finite-N physical-ideal error is `N*abs(delta_a)*P`.

## Interpretation and limits

The W046 diagnostic already showed its late DC raw recurrence departing from exact arithmetic. W049 independently establishes the expected magnitude, validates an a priori bound over broader rates/inputs, and demonstrates sensitivity to actual coefficient/index bugs. The original `1e-12` check is therefore a numerical false positive in these cases.

Keep W046's original failed engineering flag and `development_eligible=false` unchanged. Root may use this evidence to define a new qualification epoch with a mathematical numerical-validator gate, then run the previously conditional 248-waveform, native, state, and sanitizer checks. This report provides no automatic waiver of matching gates, future-level behavior, or any audio regression. It also makes no vendor-button, audible-identity, MPC CPU, or hardware claim.

`BUILD.json` preserves the initial setup failure: the compiler did not discover standard C++ headers. It occurred before any scientific output. `SETUP-CORRECTION-FREEZE.json` and `run-v2.py` add the installed macOS SDK/include paths only. The original plan, runner, bounds, gates, and failed build remain intact.

No production/Git/device files changed. No audio arrays or reference captures were created. The local reducer library is an experiment artifact and must not be published with source results.
