# Experiment08 v2: natural DF2T

**Rejected at the second required sonic witness; partial coverage.**

The exact same candidate source/library as v1 passes the original root static criterion: 2,000 section/Shelf comparisons, maximum absolute difference `1.514378900058233e-13` against `1e-8`; impulse onset frame0. V1's additional bit-exact unity check remains failed (2,834,770 nonidentical samples) and its zero-audio stop report remains unchanged. Root authorized this separate diagnostic because exact internal float64 equality was an agent-added implementation constraint, rather than a reference-fidelity gate. No source/model/tolerance fit or unity fallback occurred.

| Fixed witness | Baseline | DF2T | Outcome |
| --- | ---: | ---: | --- |
| q2 full absolute RMS | 0.6674747414 | 0.01219846785 | 98.17245% reduction; primary passes |
| q2 unexpected ceiling channel samples | 101,302 | 0 | Pass at both .989999 and .99 |
| case08 first480 relative RMS | 0.03680020008 | 0.04993468968 | Material regression |
| case08 first480 peak error | 0.2736123577 | 0.3329299539 | Material regression |
| case08 full unexpected ceiling channel samples | 1,273 | 1,295 | +22; veto at both thresholds |

All four original material records are retained: two original aliases each for first5ms and first20ms. The declared supplemental first480 score duplicates the original first5ms windows and is reported separately, without pooling. There are no observed strict losses in the tested records. Full case08 raw RMS also increases (0.1066382807 to0.1080911210); its full peak error remains1.980000019.

Coverage is **2/224 full streams, 27/4,259 named windows, 29/4,483 original records**, plus one supplemental prefix. Full raw outputs for both rendered streams are retained. Remaining222 streams, including coldSoft44.1, AutoSoft96, near-unity and conditioned scalar-map cases, were not rendered after the decisive veto. Full-suite/nested means are unevaluated. All baseline scores were independently recomputed exactly against authoritative currentmain224 metrics; zero-energy/undefined-RR flags and clipping counts are retained. All API latency readings are zero; no audio FIFO was added.

Only the fullbank ShelfSection state connection changes in the private exactmain14090 archive: `y=b0*x+s1; s1=b1*x-a1*y+s2; s2=b2*x-a2*y`. Coefficients, Q/order, root, dynamics58c4/oldgeometry, gains, curves and control timing remain unchanged. Natural states reset0 and remain active atunity. Earlier scalar/earlystate results remain limited or rejected; this does not rescue them or identify vendor architecture.

`FREEZE.json` fixes source/library/data/helpers, gates and order before v2 sonic outputs. `ROOT-GOVERNANCE-CORRECTION.json` records the v1 issue. `REPORT.json` contains every scored original window and all failures; `SUMMARY.json` provides explicit coverage and failure counts. Source manifest, patch and full output pins are local. All v1 and v2 frozen pins reverified unchanged. No production, Waves/reference-plugin, device, install, Git index, push or merge actions occurred. No fresh acceptance, promotion or audible identity is claimed.
