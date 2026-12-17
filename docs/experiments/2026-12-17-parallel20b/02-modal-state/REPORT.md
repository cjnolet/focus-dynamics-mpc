# Conjugate-pole modal-state shelf

Rejected after the complete fixed eight-case panel. The realization is statically equivalent and stable in the frozen engineering checks, but loses four near-unity strict records and worsens the case08 startup and unexpected clipping count. No production change qualifies.

Only `ShelfSection` differs in a private archive of exact main `1d4bb919`. Existing pole/zero coefficients, gains, float sixth-root, analysis/detector, bounded Knee, old0.5.0 crossovers, master routing and controls remain unchanged. This is distinct from prior DF2, DF2T, TPT and normalized Schur realizations; their failures remain failures.

For `p=u+iv`, `u=-a1/2`, `v=sqrt(a2-u²)`, `E1=b1-b0*a1`, `E2=b2-b0*a2`, define `R=E1/2-i(E2+u*E1)/(2v)`. The state is the complex output amplitude: `y=b0*x+2Re(m)` then `m_next=p*m+R*x`. Coefficient changes retain `m` unchanged. Its frozen transfer is `b0+z^-1[R/(1-p*z^-1)+conj]`, reproducing the existing numerator and denominator, including direct feedthrough. Pole/residue arithmetic uses the original double coefficients and long-double intermediates before storing double states. At unity, residues are exactly zero; prior modal state continues to decay. There is no forced-wire branch, history clearing, state transport or audio FIFO.

The three fixed Q values exceed0.5, the15 crossovers are positive, and the supported root ratios are positive. All2,025 prospective domain checks, including8–192kHz and the wider0.0001–10000 ratio extremes, retain finite conjugate poles: maximum radius0.999999949312, minimum imaginary part5.01675e-8. Maximum normalized coefficient reconstruction residual is5.55087e-16. An unexpected supported-domain degeneracy is an invalidity stop; no fallback was added. The repeated-pole mathematical limit and exact Jordan expression are documented in `FREEZE.json`. Finite individual conjugate residues generally cannot continue through coalescence; that out-of-domain limit is not an executable alternate model.

All480 fixed-transfer comparisons pass the prospective1e-8 absolute bound. Maximum absolute error is2.16637e-10; maximum error relative to candidate peak is8.09708e-11, reported separately without relaxing the absolute bound. The grid reuses the prior480-row section/cascade tests for comparability. Every output is finite, reset repetition is bit-exact and signal onset is unchanged. All144 frozen switching cycles pass. With zero input, `|m_next|²=|p|²|m|²`; maximum observed zero-input energy increase is5e-324. Modal injection is not normalized to unit energy, so peak state energy864.405 is descriptive.

All eight full streams and all511 original named windows were retained (519 original records), plus the requested first480 and first882 supplemental prefixes. These include correlated aliases; the case08 first480 also appears as an original named window. Every saved scalar was independently recomputed from the completed arrays. All eight normative b95 baseline renders were bit-exact and their saved scalars verified before candidate audio. Raw128 calls, original control boundaries, physical requests, silence, clipping, projections and zero-reference flags are unchanged. No gain/time/phase fit, alignment or reference-plugin load occurred.

| Full stream | Baseline ABS | Modal ABS | Unexpected clipping, baseline→modal |
| --- | ---: | ---: | ---: |
| q2 Soft96 | .6674747414 | .01219819958 |101302→0 |
| case08 strong-limit96 | .1066382807 | .1080293246 |1273→1297 |
| guard cold Soft44.1 | .001057525590 | .001057680036 |0→0 |
| Auto-active Hard manual48 | .000383572191 | .000376276757 |0→0 |
| Auto-active Soft manual48 | .000372442319 | .000365528919 |0→0 |
| Auto-active Hard manual96 | .0000795039173 | .0000774647027 |0→0 |
| Auto-active Soft manual96 | .04909554399 | .000120305006 |1356→0 |
| Near-unity unseen06 | .000606220849 | .000604789357 |0→0 |

q2 meets its target with98.17249% lower ABS and zero unexpected clipping under both0.989999 and0.99 conventions. Both panel aggregate groups improve, including the seven streams excluding q2. These gains do not override five material original records: four correlated case08 startup records and one near-unity event window. The additional case08 first480 score repeats that material failure: RR.03680020008→.04973196142 and peak.2736123577→.3318931311. Case08 unexpected clipping increases by24 channel samples. Four near-unity records lose strict status, including the long segment whose RR remains below1e-4 but whose peak exceeds1e-4. All four Auto-active streams pass the record-level gates. The guard44 first882 passes its gates (RR.00908461645→.00898640463; peak.00212878734→.00213117152).

The fixed panel therefore fails. The remaining216 streams were not rendered, and nested193/192,195/194,199/198 and224/223 means are unevaluated. All16 measured channel onsets match input and baseline; all API latency readings are zero. Filter/detector timing is separate from signal onset.

`SUMMARY.json` retains every gate failure and scalar case/prefix result; `RUN.json` retains every original window. `candidate.patch`, `FREEZE.json`, `SAVED-ARRAY-AUDIT.json`, source/library manifest and final pins make this one-candidate result reproducible. All387 IDs,15 controls, four programs, UIDFQsg, statev2/8944bytes, FreqHeads and version are preserved by source inspection. Native format, sanitizer, CPU and hardware tests were not run. No reference capture, production edit, install, restart or deployment occurred. All evidence is previously seen development data and establishes no vendor architecture, fresh acceptance or audible identity.
