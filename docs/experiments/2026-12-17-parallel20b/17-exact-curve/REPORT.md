Rejected: analytic double evaluation of the CURRENT represented Priority/Tilt curve constants did not meet its frozen improvement target. No production change is proposed.

Only `updateCurve` differs from exact main `1d4bb919`. The private source archive retains the current float frequency grid, all parameter clamps, represented fitted literals, normalization and shapes. It replaces local LUT/float arithmetic with `std::log2`, `std::pow(10,…)` and the same-sigma Gaussian `std::exp`, followed by one float conversion per final amplitude. The existing represented `.3010299956639811952f` log conversion coefficient is deliberately promoted unchanged. The master amplitude LUT, detector, gain/root lookup and all other DSP remain unchanged. These equations are an approximation-sensitivity test, not a vendor-exact curve law.

All fixed 24 streams completed: 16 original factorial cases plus COMMON8, 687 original named windows and both declared startup prefixes, totaling 713 records per model. All 24 private-baseline renders reproduced the authoritative b95 arrays bit for bit and full/named baseline scalar scores exactly before candidate audio was scored.

| Gate / measure | Result |
| --- | --- |
| Factorial16 mean ABS | `0.023378991726110635` → `0.023378991997010934` |
| Required factorial improvement | At least `1e-7` lower; actual `-2.7090029872112176e-10` (negative is worse): **failed** |
| Panel23 excluding q2 mean RR | `0.39326605316115032` → `0.39326605631713657`: **failed** `1e-10` nonincrease allowance |
| Baseline strict passes lost | 0; 87 strict records retained |
| Material RR/peak regression records | 0 |
| Increased unexpected-ceiling counts | 0 |
| Full streams bit-identical to baseline | 8 of24 |

The aggregate panel24 ABS/RR improves, driven by a small q2 change; that does not override the failed factorial target or excluding-q2 mean gate. All 93 positive-delta records remain in RUN. Full224 and its nested193/192,195/194,199/198,224/223 means were not executed because the necessary panel failed. Original clipped samples, all correlated/aliased windows and 32 zero-reference/undefined-RR records per model remain intact.

The independent Python scalar math oracle agrees with the C++ candidate after float32 rounding on all 57,600 amplitudes from 3,600 frozen control rows, bit for bit (postfloat peak difference0, within frozen1e-8). Maximum relative rounding from the prefloat result is5.867766e-8; baseline LUT-vs-oracle peak difference is1.6689301e-6. All600 disabled-Priority/Tilt0 static rows are unity. Nine Manual/noPriority/Tilt0 audio comparisons match baseline exactly. All15 block/reset comparisons pass bitexact at44.1/48/96k; all API latencies are0, deterministic stereo/SIDE onsets are frame0, and every measured panel onset matches baseline. No audio FIFO was added.

A separate saved-array checker by the same worker recomputed all1,426 model/record scalars, clipping counts and panel means exactly; this is a second implementation, not an independent reviewer. `SAVED-ARRAY-AUDIT.json` records it. `REPORTING-NOTE.json` clarifies the frozen plan's neutral-comparison prose count; numerical code and freeze remain unchanged.

`PLAN-FREEZE.json`, `candidate.patch`, `SOURCE-LIBRARY-MANIFEST.json`, `STATIC-ORACLE.json`, `ENGINEERING.json`, `BASELINE-PARITY.json`, `RUN.json`, `SUMMARY.json` and `FINAL-PINS.json` retain the complete local evidence. All plan pins verify unchanged. Libraries, dense arrays and cached reference material stay private. No reference plugin was loaded, and no production checkout, native/UI wrapper, hardware, installation, version, push or merge was changed. This development rejection establishes neither audible identity nor a vendor architecture.

Plan SHA-256: `bcd4d98ac22a2a3c7d6b0d4f2b7d7beb12ab563550e507127f3449baf9ac3dd8`
Candidate core SHA-256: `6f09659f830c726511c0313c7f30b7703ac2a1684ed9588a9896b1f9ab3ec402`
Candidate dynamics SHA-256: `7e928d60e5855e40ee698f4c4ceef0571527162d531cf1eda10b5a5dff541747`
