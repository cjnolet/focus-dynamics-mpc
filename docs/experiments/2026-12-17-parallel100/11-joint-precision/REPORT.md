# E051–E055: joint residual-state and numerical precision tests

All five fixed models are rejected. Each retains E016’s burst/q2 improvement while leaving the same cold480 material regression and one extra clipped channel sample versus main. All engineering/Decimal checks pass. There is no source eligible for promotion.

| ID | Change on E016 | Cold480 RR | Max root relative error | Outcome |
| --- | --- | ---: | ---: | --- |
| E051 | Float band gains, analytic binary64 sixth root of binary64 quotient | 0.043631752864 | 4.73847e-16 | Rejected |
| E052 | Double band gains, unchanged float LUT root | 0.043633007921 | 1.42673e-07 | Rejected |
| E053 | Double band gains and analytic binary64 sixth root | 0.043631759007 | 5.56188e-16 | Rejected |
| E054 | E016 with analytic double Priority/Tilt curve | 0.043632947236 | 1.42673e-07 | Rejected |
| E055 | E016 with double threshold target conversions only | 0.043632920527 | 1.42673e-07 | Rejected |

Main cold480 RR is .036800200075 and E016 is .043632933513. Accurate analytic roots reach sub-6e-16 relative numerical error, yet the cold480 mismatch persists around .043632. Double band storage, analytic Priority/Tilt evaluation and double threshold target conversions likewise leave the blocker. This narrows the tested precision hypotheses; it does not prove the remaining model or vendor architecture. Prior precision-alone studies remain rejected.

Each model completed8 full/511 named records, both startup prefixes and both11s no-QM streams. No strict match is lost; the same physical first480 interval has two original aliases plus one supplemental duplicate. Both clip conventions increase1273→1274. All eight means improve greatly versus main, driven by the inherited E016 correction, while joint-model changes versus E016 are tiny and not uniformly improvements. No224/fresh/native extension qualified. No listening establishes audible identity.

Static/domain/cycle/state tests run normally and under ASan/UBSan; actual core paths, float public gain interface, Decimal oracles, block/reset/onset checks and saved-array rescoring are preserved. Main-relative and E016-relative patches are separate. Source-only archives preserve FreqHeads/UIDFQsg/387IDs/statev2-8944/four programs and all wrapper source byte-for-byte. No native validation is claimed.

The prefreeze compiler setup correction converts zero-padded E IDs to decimal macros and adds the broad domain probes before tests. Original build metadata is retained. The additive no-QM archive preserves complete changed arrays and reproduces original bins, without replacing the first-run results. No numerical fallback, fitted delay, gain/alignment, new plugin loads, device action or source promotion occurred.
