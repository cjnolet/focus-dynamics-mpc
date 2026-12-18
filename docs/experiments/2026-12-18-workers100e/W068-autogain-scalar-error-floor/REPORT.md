# W068: Auto Gain/Mix scalar error floors

**A dominant wet-scalar correction remains geometrically plausible for aggregate energy, despite the exact scalar rejection. It cannot remove the large transient and tail peak floors.** No gain was inferred and no corrected waveform or DSP candidate was computed.

The unrestricted framewise scalar leaves only **3.13–3.77%** of W038 Auto Gain's full fixed-law error energy and **6.00–8.36%** of W060 Mix's. Thus this optimistic mathematical class permits roughly 96–97% and 92–94% energy reduction, respectively. That is approximately 80–82% and 71–76% RMS-error reduction. A feasible causal, smooth, positive gain law has not been demonstrated. Exact nonzero determinant alone was too weak a reason to deprioritize scalar-law research.

The table reports each complete original four-second stream. V means normalized digital amplitude with full scale1, not measured analog voltage. RR is normalized to the entire target output, including its dry signal. The peak column is a guaranteed lower bound on the corrected worst-channel peak, not a rendered error peak.

## W038-AutoGain

| Pair | Original fixed RR | Wet-scalar RMS floor V | Wet-scalar RR floor | Irreducible error energy | Peak lower bound V | Original fixed peak V |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| hard-r048000 | 0.03091575 | 0.000278952 | 0.00599939 | 3.7658% | 0.00546517 | 0.00725119 |
| soft-r048000 | 0.02406107 | 0.000211759 | 0.00464264 | 3.7231% | 0.00329174 | 0.00513319 |
| hard-r096000 | 0.03096498 | 0.000254452 | 0.00547411 | 3.1253% | 0.00531728 | 0.00728743 |
| soft-r096000 | 0.02410102 | 0.000207538 | 0.00455082 | 3.5654% | 0.00321865 | 0.00518438 |

## W060-Mix

| Pair | Original fixed RR | Wet-scalar RMS floor V | Wet-scalar RR floor | Irreducible error energy | Peak lower bound V | Original fixed peak V |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| hard-r048000 | 0.10805834 | 0.001452539 | 0.03123957 | 8.3578% | 0.02711514 | 0.03010121 |
| soft-r048000 | 0.10001270 | 0.001185574 | 0.02599274 | 6.7545% | 0.02176204 | 0.02765656 |
| hard-r096000 | 0.10830646 | 0.001362469 | 0.02931131 | 7.3242% | 0.02824162 | 0.03052331 |
| soft-r096000 | 0.10015671 | 0.001118911 | 0.02453509 | 6.0009% | 0.02383029 | 0.02785132 |

Mix's peak lower bound is .02176–.02824 V against original .02766–.03052 V peaks. Its mid-off tail is especially constrained: lower bounds .01215–.01835 V against original .01219–.01856 V peaks. Auto Gain also retains .003219–.005465 V peak lower bounds. All nine original windows remain available; the whole-stream energy result does not erase these local problems. This supports pursuing scalar law for broad RMS improvement while retaining structural/profile/dry-routing/transient work as necessary for the peak errors.

Scaling the *entire mixed output* is a different and much worse class on this panel: full Auto Gain floors are RR .01064–.01715, and Mix floors .4743–.5771. The dry component therefore matters. The common-dry and entire-output classes are distinct affine/linear lines, so their floors are not assumed to be ordered as a general theorem.

For stereo vectors u and v, take a unit vector perpendicular to u. Every v−a*u has the same perpendicular component. Its magnitude is |det(u,v)|/||u||, and the parallel component can in principle vanish for an arbitrary real scalar. This proves the exact minimum Euclidean distance without calculating that scalar or a projected signal. If u=0 exactly, the span is {0} and the distance is ||v||. No audio epsilon or validity mask is used. Channel-RMS is sqrt(sum(distance²)/(2N)); RR is sqrt(sum(distance²))/||whole target||. Each stereo frame also forces a worst-channel absolute error of at least distance/sqrt(2).

W038 uses u=Manual−(1−b)x and v=Auto−(1−b)x. Its fixed comparator is the unchanged measured makeup-table/20ms law. W060 uses u=AutoMix100 and v=AutoMix63−(1−b)x; since b>0, span(b*u)=span(u), and its fixed comparator remains (1−b)x+b*AutoMix100. Both use the original unity-reset, before-sample 20ms Mix recurrence and actual public-control readbacks. These are two different reference-routing questions. Neither is a direct currentFOCUS-versus-IDX score.

The conservative floor also subtracts terminal float32 arithmetic and the predeclared W050/W060 binary32 blend uncertainty before division, then uses an upper bound on ||u||. For shared dry uncertainty h=delta_b*x, det(u+em+h,v+ea+h) has a correlated dry term delta_b*det(x,v−u); its delta_b² term cancels exactly. Cross-terms delta_b*det(x,ea−em) are explicitly included here. Mix instead has only v's dry uncertainty. Norm bounds include the corresponding source uncertainty. This is a deliberately loose numerical class; a tiny or zero lower bound does not prove an exact physical relation. Full budgeted RR floors remain .00382–.00560 for Auto Gain and .02409–.03096 for Mix. Computational-only roundoff changes full RR floors by at most4e−16. The former determinant in V² is never reported as an audio-amplitude residual.

No source or target stereo vector is exactly zero in the actual panel; all observed product-underflow and nonfinite counts are zero. Pure-SIDE prefixes have exactly zero geometric floor in both panels. All eight original zero-MID/undefined-RR waveform records and denominator flags remain unchanged. Additional guarded synthetic tests exercise the actual zero-span and undefined energy-fraction/dBFS paths:15 fixtures and all nine zero-input records pass. Zero error-energy denominators produce null fractions with explicit undefined flags, not invented percentages.

All source/input/reference hashes, exact normalized requests/readbacks, same-component attestations, rates, controls, bounds and original windows were validated before scientific scores. The unchanged current source/library renders12 unique streams,6,912,000 channel samples, with raw128 calls, fresh scoped-denormal cores and reported API latency0. Every common-dry geometric floor is inside its conservative budget. Arbitrary time-varying scalar nonlinear positives pass; the fixed active opposite-channel one-pole spectral negative is detected at both rates and knees. Analytic zero/parallel/orthogonal/very-small-vector controls pass.

The independent standard-library audit imports no runner, NumPy, DSP, generator or control helper. It reconstructs the known blend in closed form and obtains the distance from a unit-perpendicular dot product, using math.fsum. All48 full/prefix/active raw floor reductions and72 selected80-digit Decimal frame checks pass; maximum reported scalar difference is5.73e−13. This audit does not independently reconstruct the conservative perturbation budget or all nine-window fixed-waveform reductions. The latter216 records reproduce their prior metrics exactly, maximum difference0; no score or original W038/W050/W053/W060 verdict was replaced by the floors.

The pre-score freeze failed once because it attempted to hash a W055 temporary input already cleaned by its capture host. SETUP-CORRECTION.json retains the failure. The identical permanent W038 source plus exact generated/attested fullwet hash replaces only that nonexistent-path dependency; no equation, guard, window or interpretation changed. PLAN-FREEZE.json was then sealed before engineering or reference scores. The detailed RESULT.json and ENGINEERING.json remain immutable; FINAL-RESULT.json is the concise handoff.

This is seen cached development evidence from a375Hz MID/Nyquist SIDE witness. The scalar floor is an unweighted magnitude bound, not an error waveform to audition. It establishes neither audibility nor inaudibility, perceptual similarity, a practical scalar law, unique vendor architecture or an accepted correction. Negative, unbounded, discontinuous and noncausal framewise scalars are deliberately allowed in the lower-bound class. No fresh reference, full248 candidate regression, actual387/native/ARM/state/UI integration, hardware CPU/roundtrip or listening test was performed. API latency differs from causal filter/envelope phase. No FIFO, delay alignment, resampling or extra priming/reset was added.

Only this assigned lane was written. No vendor load, capture, saved generated audio, corpus, DSP/source/Git/device mutation, installation, restart or subagent occurred. Root retains ownership of candidate selection and acceptance. Reproduce with the existing Focus .venv Python: experiment.py freeze, engineering, reference; audit.py; guard_tests.py; finalize.py, each once in a clean owned lane with the same pinned inputs.
