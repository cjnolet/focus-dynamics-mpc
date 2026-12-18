# Five invariant-defined unity projections, E006–E010

All models use the same factored natural residual recurrence away from exact unity. Let the current residual companion state before a sample be `(e1,e2)`, with `A=[[-a1,-a2],[1,0]]`. At exact unity the unforced residual prediction is `u=-a1*e1-a2*e2`, `v=e1`. The emitted output is forced to the current dry input, and the next residual state is `(0,v+rho*u)`. Input histories advance normally. These five rho laws derive from distinct fixed-coefficient invariants; they are not a fitted scalar sweep.

E006 minimizes `(s_new-s_pred)^T P (s_new-s_pred)` subject to `s_new[0]=0`, where `P=I+A^T P A`. Writing `D=1-a2²-a1²(1-a2)/(1+a2)` gives `P11=2/D`, `P12=a1*a2*P11/(1+a2)`, `P22=1+a2²*P11`. Differentiating over the free second component gives `rho=P12/P22`. Production evaluates the equivalent ratio `2*a1*a2 / ((1+a2)*(1+a2²)-a1²*(1-a2))` without constructing large P entries. Exact projection loses energy `(P11-P12²/P22)*u²>=0`; a frozen-coefficient step itself loses the old state's Euclidean squared norm. This is a local guarantee in the CURRENT P metric. Coefficient changes also change P, so no common-metric or global arbitrary-switching stability follows.

E007 preserves the predicted first difference, `u-v`. Since the externally forced present residual is zero, its new first difference is `-w`, requiring `w=v-u` and `rho=-1`.

E008 preserves the next zero-input residual. Original next output is `[-a1,-a2]*(u,v)`; projected next output is `-a2*w`, requiring `rho=a1/a2`.

E009 preserves the sum of all FUTURE zero-input residuals, excluding the current sample. With `H=1+a1+a2`, the row is `e1^T A(I-A)^-1=[-(a1+a2),-a2]/H`, giving `rho=(a1+a2)/a2`.

E010 preserves the first temporal moment of all future zero-input residuals, with sample weights j for j>=1. Its row is `e1^T A(I-A)^-2=[-(a1+2*a2),a2*(a2-1)]/H²`, giving `rho=(a1+2*a2)/(a2*(1-a2))`.

The domain check explicitly requires stable frozen poles and `0<a2<1` for each unity system. The current three Q values exceed0.5; nevertheless actual rounded coefficients, inverse matrices and denominators are tested rather than assumed. A preflight failure invalidates that model; no fallback is invented. The 80-digit Decimal oracle uses exact binary64 coefficients and generic 2x2 resolvent products to check the tail rows, rather than merely repeating the simplified production expressions.

For fixed nonunity coefficients, factored c0=b0−1, c1=b1−a1, c2=b2−a2 give `y=x+e` with the original fixed transfer. At fixed unity from reset the emitted transfer is exactly wire. Their time-varying state resets differ from main's partial residual clear, C07's always-emitted NoID, C16's naturally advanced hidden state, and prior both-state clearing. Existing failures of those earlier models remain failures. No latency/FIFO, fitted gain/time/phase, case-specific switch or output-dependent choice is introduced.

All five models are source-frozen together before test outputs. E006 retains the original explicit224 diagnostic obligation. E007–E010 complete Common8 and both no-QuickMatch26/27 diagnostics; only a fully qualified eight-case panel and engineering may extend them to224. Canonical data are seen development evidence, not fresh acceptance.
