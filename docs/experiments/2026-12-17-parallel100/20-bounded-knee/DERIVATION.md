# Fixed bounded Knee correction hypotheses E096–E100

These five new hypotheses ask whether the existing small correction path can
retain useful geometry from the full maps rejected in E081–E085 while preserving
the main branch's transient behavior. They do not recount the five full maps as
new results. The distinct tested functions are the bounded functions below.

Let `k` be the unchanged smoothed Knee value, `H` the unchanged Hard gain,
`S` the unchanged Soft gain and `L=H+k*(S-H)`. Current main uses
`L+(1/16)*(R-L)` at interior values, where
`R=min(1,t/max(e+k*t,1e-30))`. These candidates retain the exact existing `1/16`
factor and replace only `R`. There is no coefficient, weight or tau sweep.

Every candidate returns the exact original `L` at `k==0` or `k==1`. At interior
values its result is `L+(1/16)*(A-L)` with these five different alternatives:

* E096: `A=1/((1-k)/H+k/S)`, a linear reciprocal-gain denominator.
* E097: `A=sqrt((1-k)*H*H+k*S*S)`, linear gain-power interpolation.
* E098: `A=t/(t^(1/k)+e^(1/k))^k`, an analytically defined detector soft maximum,
  evaluated with log-sum-exp to avoid enormous intermediate powers.
* E099: `A=H+k*k*(3-2*k)*(S-H)`, the cubic Hermite endpoint-slope map.
* E100: `A=H+sin(pi*k/2)^2*(S-H)`, a sinusoidal endpoint-slope map.

These are not five parameter settings on one function. The first interpolates
inverse attenuation, the second squared amplitude, the third detector-domain
power, and the last two use different endpoint-constrained trajectories. The
shared attenuation comes from the already shipped correction, not optimization.
The historical geometric/log-gain law remains excluded as a repeated idea.

All five use the exact E056 shelf state policy. Threshold/profile/detector and
envelope laws, gain floors, control poles, Output/Mix/Bypass and Quick Match are
unchanged. Native branding, 387 ordered IDs, state version/size, four programs and
version505 stay byte-identical. There are no audio queues or intentional delays.

All five source/model/library/data/gate plans freeze together before outputs.
The fixed panel is Common8 plus the six original `guard-knee-` cases, preserving
all original named windows and the two cold-prefix aliases. Every finite model
finishes this panel and both existing11-second no-Quick-Match streams. Full224
replay is conditional on unchanged main strict/material/count/mean gates and
engineering/block partition checks. All comparisons with E056 are separate.
Saved full E081–E085 counterparts are compared where present; their source and
array pins are frozen, and no unavailable old arrays are silently reconstructed
as original evidence.

Normal and ASan/UBSan curve-domain, exact endpoint arithmetic, block/reset/onset
checks accompany a separate70-digit Decimal evaluation of the bounded equation.
E056's existing shelf engineering is reused with attribution. No new Waves
loads, fitted gain/time/phase, alignment, resampling, hidden priming, extra reset,
hardware action, listening or production promotion occurs in this lane.
