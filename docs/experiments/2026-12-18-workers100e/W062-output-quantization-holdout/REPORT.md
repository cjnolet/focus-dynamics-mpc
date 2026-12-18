# W062: prospective Output quantization holdout

**The frozen W059 ties-away-from-zero law fails the fresh holdout. Do not promote the private patch.** This is a valid scientific rejection, with all original guards and records retained; it does not change W059’s narrower cached result or the original W055 failures.

Root acquired exactly two once-only neutral pure-SIDE streams at 48/96 kHz after one complete uint32-exact cached validation. Each stream contains the same frozen 23 Output levels, 250 ms each. Component/readbacks/shape/finite/API-zero checks pass. The worker loaded no vendor plugin. An independent reducer rerun and capture audit reproduce the root-invoked scalar result exactly.

| Rate | Quantized full RR | Continuous full RR | Quantized peak error | Failed primary windows |
| --- | ---: | ---: | ---: | ---: |
| 48 kHz | 0.0004413223771 | 0.003523223052 | 0.00005843350664 | 6 / 47 |
| 96 kHz | 0.0004413766340 | 0.003525544794 | 0.00005845818669 | 11 / 47 |

Only 77 of the 94 original stereo full/level/settled records pass RR ≤ 1e-4 **and** peak ≤ 1e-6. The exact public −3.75 dB tie is the main persistent failure: the settled primary RR is approximately 0.01143788 at both rates, with peak error 0.00005839858204. This is not solely a startup discrepancy. The following +0.75 dB segment fails during transition from that state, while its settled window passes. The +24 dB target’s settled peak also exceeds 1e-6 at both rates; some other 96 kHz event peaks fail. No samples, transients or failed windows were omitted.

Full RR improves by approximately 87.47% over the fixed continuous predictor, but the improvement is about 7.98×, below the preregistered 10× negative-comparator requirement. Both the primary guards and that requirement fail. No replacement rounding rule or post-result numerical allowance was tested or selected.

The independently written public Output encoder/inverse, exact signed ties, source amplitude table and per-event 20 ms recurrence were frozen before capture. A private exact-law core is bit-exact to the mathematical predictor for all 828,000 frames and 46 event samples. Raw128 processing, 1/37/512-block prefixes, fresh-instance repeats and same-instance reset checks pass. Input and output first signals are frame zero; API latency is zero. These engineering checks establish that the frozen implementation was tested as intended; they do not override the reference failure.

The combined-target diagnostic is identically the primary model because these Manual/Threshold-zero streams have zero makeup. This holdout cannot identify rounding before versus after makeup; W059’s cached paired study remains the separate evidence for that ordering. All 846 records across three fixed predictors and stereo/MID/SIDE quantities remain in RESULT.json.

The minimal candidate.patch is research-only and rejected under this holdout. No production/shared worktree, Git, device, saved-state, native387, ARM, UI, listening or deployment work was performed. No candidate audio is retained. Full248 and broader active/AG/Mix/limiter qualification were outside this scope and are not claimed.

The original root request’s interpreter metadata used an incorrect ancestor. ROOT-COMMAND-CORRECTION.json preserves that setup correction; root used the exact interpreter provided before acquisition. Law, schema, source driver and all numerical gates stayed frozen. See SUMMARY.json for compact metrics, INDEPENDENT-CAPTURE-AUDIT.json for acquisition checks, and FINAL-PINS.json for sealed hashes.
