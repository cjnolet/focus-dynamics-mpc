# Reverse SOS order inside each audio shelf

**Rejected.** The complete fixed eight-case development panel misses both q2 targets and introduces ten material named-window regressions plus one unexpected-clipping count increase. Full224 was not triggered; its nested mean gates remain unevaluated.

The sole source edit reverses the three existing Q sections within `live::Shelf`: Q1.93185165 → Q0.70710678 → Q0.51763809. Coefficients, sixth-root approximation, Direct Form I recurrence and unity/history semantics are unchanged. Shelf/band order, audio geometry, analysis, detector, gain curve, master path and Mix are unchanged. This is distinct from reversing the entire bank or changing state realization. All 523 archived source files were checked; only the Q-array line differs. MPC387/state8944/FreqHeads source remains unchanged.

At a fixed ratio, each section is a scalar LTI transfer function; their product commutes algebraically. Time-varying section operators need not commute. All 504 frozen fixed-coefficient comparisons pass the prospective bound `absError <= 1e-8 + 1e-8*referencePeak`. Maximum absolute error is 4.84178031e-10; maximum error relative to reference peak is 2.05031510e-10. The largest fraction of the permitted bound is 0.00727270. These roundoff checks do not relax the sonic gates.

Unity output, reset reproduction and finite modulation cycles pass. Whole-core block sizes 1/37/128/512 and reset reproduction are uint32 exact at 44.1/48/96kHz. Both channels retain measured impulse onset 137 at input onset 137; reported latency is 0. The source contains no new delay/FIFO.

| Fixed full case | Baseline ABS | Candidate ABS | Unexpected samples baseline→candidate |
| --- | ---: | ---: | ---: |
| q2 Soft combined96 | .6674747414 | .6673967374 |101302→101273 |
| case08 limiting96 | .1066382807 | .1067155480 |1273→1272 |
| cold Soft44.1 | .001057525590 | .001057818250 |0→0 |
| Soft manual96 | .04909554399 | .05097685158 |1356→1442 |
| Hard manual48 | .0003835721908 | .0003835721771 |0→0 |
| Soft manual48 | .0003724423195 | .0003724425964 |0→0 |
| Hard manual96 | .00007950391730 | .00007950388382 |0→0 |
| near-unity Priority48 | .0006062208492 | .0006060945029 |0→0 |

The q2 ABS reduction is 0.0116864%, below the required 90%; unexpected clipping is still nonzero. No strict passes are lost: all 60 original named strict passes remain; none of these eight full records passed strict at baseline. All ten material regressions occur in Soft/manual96 named windows. They include correlated/aliased windows; repeated labels remain separate original bounds and quantities in `SCALAR-SUMMARY.json`. The normalized SIDE release window RR increases .2943636→6.822955 and normalized peak error 9.979064→64.177959. These projected values are not raw audio peak levels. Unexpected raw channel samples increase by 86 on that stream under the unchanged `.989999` / reference-below`.9` rule; legacy`.99` counts are retained.

The predeclared first480 case08 prefix slightly improves (RR .03680020→.03659700), while first882 coldSoft44.1 slightly worsens (.00908462→.00909339); neither adds a material failure. These extra prefixes are retained alongside every original window.

Coverage is 8 full + 511 original named records, plus 2 declared prefixes, total 521 scalar records. All input frames, original controls, event bounds and projections are retained; all 16 zero-reference records keep undefined-unfloored-RR flags and the original numeric denominator convention. Authoritative current-main b95 baseline scalars and freshly rendered baseline CAPI arrays were checked before canonical candidate outputs. An additive saved-array audit reproduces all 519 original full/named records exactly. Raw 128 calls end only at original control boundaries, with a fresh core per stream. All frozen pins remain unchanged.

Source/main is exact`1d4bb919`; see `candidate.patch`, `SOURCE-LIBRARY-MANIFEST.json`, `PLAN-FREEZE.json`, `SCALAR-SUMMARY.json`, `SAVED-ARRAY-AUDIT.json` and final pins. The source/library/static grid/panel/proof/gates were frozen before outputs. No model tuning, reference-plugin load, new reference capture, fitting, alignment, production/device change or deployment occurred. All eight references were previously seen development data. This result establishes neither sonic identity nor vendor architecture; the fixed candidate is not promotable.
