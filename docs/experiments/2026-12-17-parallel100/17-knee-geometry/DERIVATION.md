# Fixed endpoint-preserving Knee experiments

All five hypotheses use the exact E056 shelf state policy, current main's
detector, profile, Threshold states, output stage and existing Knee trajectory.
Only the map from the current smoothed Knee value to the per-band attenuation
changes. They are new candidate experiments, not five metrics on one model.

Let `k` be the existing smoothed Knee state, `e` the existing envelope, `t` the
existing band Threshold amplitude, `H=min(1,t/max(e,1e-30))`, and `S=t/(t+e)`.
Every model returns the exact old expression `H+k*(S-H)` at `k==0` or `k==1`.
The existing minimum-gain floor and final clamp remain after this calculation.

* E081 linearly interpolates reciprocal gains: `1/((1-k)/H+k/S)`. Its invariant
  is a linear effective attenuation denominator.
* E082 linearly interpolates gain power: `sqrt((1-k)*H²+k*S²)`. Its invariant is
  a linear interpolation of squared gain; there is no fitted scale.
* E083 uses the generalized detector-domain soft maximum:
  `t/(t^(1/k)+e^(1/k))^k`. The exponent is dictated by `k`: at zero its
  denominator tends to `max(t,e)`, and at one the denominator is `t+e`.
  Log-sum-exp evaluates the expression without taking enormous powers.
* E084 keeps amplitude interpolation but substitutes the unique cubic Hermite
  map `w=k²(3-2k)` with zero slope at both endpoints.
* E085 instead uses the half-cosine crossfade `w=sin(pi*k/2)²`, whose endpoint
  slopes also vanish but whose interior shape differs from the cubic. It tests
  a sinusoidal angle trajectory, not another fitted cubic coefficient.

No model varies a fitted coefficient, pole or time constant; there is no sweep
or post-result fallback. All five have different analytic interior functions.
The earlier geometric/log-gain experiment in prior20/13 is explicitly excluded,
since reusing it would not be a new idea. Prior20b/14 changed Auto Gain's target
and not these per-band interpolants; prior20b/17 changed profile arithmetic.

The exact shared E056 shelf is a promising research foundation, not production
acceptance. Its existing state/transfer/domain/switching evidence is reused with
attribution. New checks directly exercise each interpolant, original endpoint
bit patterns, full core block partition/reset/onset, and normal plus ASan/UBSan
execution. The five models are frozen together before any test output.

The fixed audio panel is Common8 followed by all six canonical `guard-knee-`
cases in inventory order, retaining every original named window. The case08
first480 and cold44.1 first882 prefix aliases remain. Every finite candidate
completes this panel and the two existing 11-second no-Quick-Match diagnostics;
full224 is conditional on all unchanged main regression and mean gates.
