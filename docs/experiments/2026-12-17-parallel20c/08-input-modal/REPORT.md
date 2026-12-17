# Input-normalized modal shelf state

Rejected after the complete fixed eight-stream panel. Fixed-coefficient engineering passes and the large q2 clipping error falls by 98.122372%, but 18 original material-regression records and one correlated supplemental prefix fail. Unexpected clipping increases in the cold strong-limiting case. No source change qualifies for promotion.

The private archive uses exact main `6212b59bd669743029914eb69af36bc1afd84c98`. Only `include/focus/live_shelf.hpp` differs. This is a distinct state convention from prior20b02: the old model retains output amplitude `m`, injects `R*x`, and emits `b0*x+2Re(m)`; this candidate retains input-normalized `z`, injects unit-weight input, and applies the current residue at output. Existing original double coefficients, float sixth-root, detector, gain law, crossovers, makeup, Mix and ceiling remain unchanged. There is no forced-wire branch, clearing, coefficient sweep, fitted waveform transform or fallback realization.

For conjugate pole `p=u+iv`, `u=-a1/2`, `v=sqrt(a2-u²)`, `E1=b1-b0*a1`, `E2=b2-b0*a2`, use `R=E1/2-i*(E2+u*E1)/(2*v)`. At each sample, output `y=b0*x+2Re(R*z)` before updating `z_next=p*z+x`. The original private field names `mr/mi` now hold real/imaginary z. For constant coefficients, `Z/X=z^-1/(1-p*z^-1)` and the conjugate pair reconstructs the original biquad numerator and denominator. Then `m=R*z` maps this state to the old output-modal form. Because R changes during modulation, keeping z fixed at an update differs from keeping m fixed. At unity R=0, output is exactly input while z continues to receive the current input history; no explicit unity branch runs.

For zero input, `|z_next|²=|p|²|z|²`. The sampled supported grid has finite conjugate poles with radius below one. This bounds homogeneous state decay under switching, not output projection magnitude or the full driven dynamics. Repeated/coalescent poles are outside the supported Q/frequency/ratio domain; the fixed guard would emit NaN and reject preflight rather than substitute another realization. The mathematical repeated-pole transfer limit is documented in FREEZE, not implemented. The compiler uses original long-double intermediates, but ARM64 macOS does not provide extended precision through long double; no extra precision is claimed.

All 480 static comparisons pass the prospectively fixed bound `1e-8+1e-8*reference_peak`: maximum absolute difference 2.16643147866e-10, maximum difference/reference-peak 8.09729369028e-11. All reset repetitions and static onsets match. All 144 switching cycles pass finite state/output and the frozen zero-input energy increment tolerance; maximum measured increment is 4.94065645841e-324. All 2,025 domain checks pass; maximum pole radius 0.999999949312. No exact-internal-unity criterion was required.

The freeze pins source, library, helpers, data, order, targets and gates before outputs. All eight b95 normative baseline renders reproduce saved arrays bit exactly before candidate scoring, and saved baseline metrics agree. The candidate completes eight full streams plus all 511 original named windows, retaining both supplemental prefixes. All 519 saved records per model and clipping counts were recomputed from original-index arrays; maximum scalar delta is 0. Aliases remain visible and are not independent failures. Every processing stream uses a fresh core, raw128 calls shortened only at original parameter boundaries, with original physical controls, silence and all clipped samples retained. No reference-plugin instance was loaded.

| Full stream | Baseline ABS | Candidate ABS | Unexpected clip count |
| --- | ---: | ---: | ---: |
| q2 Soft96 | 0.667474741408 | 0.0125326931149 | 101302 → 0 |
| case08 strong-limit96 | 0.106638280741 | 0.113032570775 | 1273 → 1338 |
| guard cold Soft44.1 | 0.00105752559031 | 0.0010565040076 | 0 → 0 |
| Auto-active Hard manual48 | 0.000383572190841 | 0.00038366574805 | 0 → 0 |
| Auto-active Soft manual48 | 0.000372442319494 | 0.000372529638155 | 0 → 0 |
| Auto-active Hard manual96 | 7.95039173033e-05 | 7.95096219067e-05 | 0 → 0 |
| Auto-active Soft manual96 | 0.0490955439878 | 0.000121518211158 | 1356 → 0 |
| near-unity Priority48 | 0.000606220849173 | 0.00062447429035 | 0 → 0 |

The fixed panel preserves every baseline strict record, but material regressions remain in new-reset08-strong-limiting-mix-output-r96000, unseen-06-near-unity-fractional-priority-r48000. Case08 unexpected clipping rises from 1,273 to 1,338 channel samples under both .989999 and legacy .99 conventions. q2 unexpected clipping falls from 101,302 to zero; the large Soft96 error also improves. Both panel means, including the seven streams excluding q2, improve: True. Means do not override the record and clipping failures. SUMMARY and RUN retain exact failed windows, metrics and deltas.

Full224 extension was conditional on passing the entire panel and was not earned. The remaining216 streams and nested193/192,195/194,199/198,224/223 mean gates are unevaluated. All16 measured input/candidate/baseline channel onsets agree and every API latency reading is zero. Filter phase and detector timing are separate from audio onset; no audio FIFO or delay fitting was added.

All current387 ordered parameters,15 persistent controls, four programs, UIDFQsg, FreqHeads, statev2/8944 and UI/version source remain unchanged by the sole shelf delta. Native/ARM format, sanitizer, CPU and hardware checks were not run for this rejected candidate. All data are previously seen development evidence; no fresh acceptance, vendor architecture, listening or audible-identity claim is made. No production/index, install, restart, device or remote action occurred.

`candidate.patch`, `SOURCE-IDENTITY.json`, `FREEZE.json`, `ENGINEERING.json`, `BASELINE-VERIFICATION.json`, `RUN.json`, `SAVED-ARRAY-AUDIT.json`, `SUMMARY.json` and final pins retain the one-candidate audit. Dense arrays, binaries, the source-only archive and reference recordings remain private.
