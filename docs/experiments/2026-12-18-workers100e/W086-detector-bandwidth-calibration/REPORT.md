# W086 — global physical detector bandwidth

**Rejected: no feasible global β.** All17 predeclared coordinates complete their21-stream training panel. Every nonbaseline coordinate fails material, clipping and panel/root-group-intersection mean gates. No candidate is selected, no fallback is used, and the reserved227 cases/full248 extension is not evaluated. This is one bounded calibration experiment, not17 independent workers or fixes.

For unchanged stored band center f and original edges lo/hi, the one parameter changes detector preparation to `lo′=f*(lo/f)^β` and `hi′=f*(hi/f)^β`. First LP upper and last HP lower receive the same scaling around their own centers. Unused first lower/last upper retain0/sr÷2. The17-point grid is `(72+i)/80`, i0…16, spanning0.9…1.1; β1 runs first as an exact control, followed by ascending nonbaseline β. **β1 has the byte-identical original header and original prepare expression**, with no pow1 rounding. Filter order, original safety/Nyquist classification, normalization, centers/crossovers, timeFactors, tables, envelopes, controls, shelves, master/Mix/limiter and wrapper are unchanged. No audio/control FIFO is introduced.

Prior BW4/BW12 trials changed order, octave replaced interior widths with a fixed octave, profile trials changed Priority/Tilt geometry, and W045/W061 changed envelopes. The scoped pre-output semantic report review found no same current-E056 edge-exponent calibration; it is not an exhaustive proof over every historical program. The pre-output freeze is `b2ddbc9aff56b52a785eae8fb05acef886d00994a9ac24ea07441f247d0a1a75`.

The prospective training set is canonical default19 union W003 fast3, deduplicated to21. Fast3 are rate analogues of one source family. Selection requires finite engineering, at least1% equal-case full ABS **and** RR reductions on fast3 with nonincreasing mean peak, no strict loss/material regression/clipping-count increase anywhere, and nonincreasing panel plus every nonempty root-group∩training mean. Feasible candidates would minimize target ABS, exact ties earliest evaluation. No feasible coordinate exists.

| β | Fast3 ABS decrease | Primary target passes | Strict losses | Material records | Clip increase entries* |
| --- | ---: | --- | ---: | ---: | ---: |
| 0.9 | +1.969542% | yes | 0 | 186 | 8 |
| 0.9125 | +1.875140% | yes | 0 | 170 | 8 |
| 0.925 | +1.754097% | yes | 0 | 155 | 6 |
| 0.9375 | +1.524716% | yes | 0 | 147 | 4 |
| 0.95 | +1.289807% | no | 0 | 139 | 4 |
| 0.9625 | +1.009526% | yes | 0 | 130 | 4 |
| 0.975 | +0.694144% | no | 0 | 117 | 4 |
| 0.9875 | +0.371446% | no | 0 | 87 | 4 |
| 1 | +0.000000% | no | 0 | 0 | 0 |
| 1.0125 | -0.357221% | no | 0 | 75 | 4 |
| 1.025 | -0.774330% | no | 4 | 108 | 4 |
| 1.0375 | -1.220940% | no | 4 | 128 | 4 |
| 1.05 | -1.664457% | no | 4 | 139 | 4 |
| 1.0625 | -2.143883% | no | 4 | 149 | 4 |
| 1.075 | -2.642340% | no | 4 | 167 | 4 |
| 1.0875 | -3.154499% | no | 4 | 183 | 4 |
| 1.1 | -3.683334% | no | 4 | 201 | 4 |

*Clip entries count both .989999 and legacy .99 conventions, so two entries can describe one stream. Named records include correlated/aliased windows. All16 nonbaseline coordinates also fail the mean gates; none is eligible regardless of target improvement.

The lowest observed target ABS occurs atβ0.9: ABS `.02157281588448305 → .021147930207701764`, RR `.31988525453648 → 0.31358498008812574` (approximately1.969542% reductions), with mean peak0.766801% lower. This is an **infeasible diagnostic minimum**, not a selected correction. It has186 material records, zero strict losses and eight clipping entries across four streams. Unexpected clip counts at .989999 rise3622→3671 (Hard88.2k),1273→2925 (reset08),4292→5166 (Knee09) and2978→3291 (Soft192k); legacy .99 has the same counts. Panel ABS worsens`.0335979108541 → .0347898596519` and RR`.131525213576 → .141192304497`. One onset stereo peak in Hard88.2k rises`.332861959934 → .387796193361`. Means do not waive any veto. The existing q2 clipping correction remains inherited from E056 and receives no W086 credit.

Each trial scores21 complete streams,827 original named windows and two supplemental prefix aliases:850 records per coordinate,14450 gate-record comparisons overall. All original samples, bounds/projections,16 zero-reference flags per coordinate, undefined/floored conventions, positive deltas and both clipping conventions remain in scalar case files. Group-labelled training means are **only the frozen group∩training subsets**, not full193/199/224/248 means. The remaining227 reserved streams are untouched by candidate rendering. Raw128 calls shorten only at original declared control bounds, fresh core per stream, without added priming/resets or fitted alignment/gain/time/phase.

Engineering passes all17 at8/44.1/48/88.2/96/192kHz. Independent Butterworth polynomial responses versus actual TPT state matrices pass20604 complex checks (max error6.150e-13, frozen bound1e-8+1e-8·abs(reference));4488 unit-peak/edge checks pass (max error5.813e-13, bound2e-8). All4692 enabled sections are stable (max pole radius.99981756163);1564 enabled and68 disabled filter instances retain current safety logic. Actual-process checks cover3247680 finite/domain assertions,11424 reset checks,306 block/reset-replay comparisons,102 neutral and102 active impulses with first signal at input sample17 and API latency0. Partition/reset exactness is a deterministic lifecycle invariant; numerical reference identity is claimed only forβ1. Causal detector phase/envelope response is separate from API/first-signal latency.

All21 newly compiledβ1 streams reproduce saved E056 uint32 audio and every full/named scalar/metadata record exactly before nonbaseline science. Every simultaneous library hides C++ symbols; `nm -gU` exposes exactly the five `focus_core_*` CABI symbols. Only isolated dynamics.hpp differs for nonbaseline β;119 other-header checks are exact. The separate same-worker scalar/source audit reconstructs all14450 record decisions, grid/source identities, mean gates and no-feasible selection using `math.fsum` (max mean difference5.552e-17). This is a separate implementation, not another reviewer or reference capture.

One prefreeze compiler include-path failure is retained in `SETUP-FAILURE-01.json`, its original draft and compiler stderr. Explicit SDK C++ headers corrected setup before the scientific freeze; no equation/grid/gate changed. Scientific execution and the scalar/source audit finish without setup errors. Trial patches, including the emptyβ1 control patch, remain under `trials/b*/candidate.patch`; no top-level selected candidate patch exists.

All source/libraries/data/helpers were pinned before outputs and rechecked. Candidate buffers were scored/discarded casewise; zero candidate audio/dense sample files are retained. No Waves loads, Git/production/shared-checkout/UI/387-wrapper edits or device actions occurred. No fresh/native387/ARM/state/UI, hardwareCPU, listening, audible-identity or vendor-architecture acceptance is established. `RESULT.json` is the scalar handoff; `TRAINING-RESULT.json`, `AUDIT.json` and `FINAL-PINS.json` retain complete decisions and provenance.
