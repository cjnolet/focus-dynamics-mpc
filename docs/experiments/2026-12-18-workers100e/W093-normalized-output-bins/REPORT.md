# W093: min-anchored physical Output bins

**Rejected on the seen W062 cache.** The one frozen min-origin law fixes the exact −3.75 dB tie but creates two other settled control errors. No alternative arithmetic or fallback was tested, and no fresh capture is requested. This is cached class discovery, not fresh acceptance.

Metadata was inspected before any audio reads. The oracle public Output mapping is piecewise around normalized 0.5; its inverse produces actual float32 controls. Nominal ±0.25/±1.25 are not exact ties. Only −3.75, +0.75 and +8.25 are exact physical decimal-half ties. Host JSON writes normalized rows with 15 significant digits: a direct binary64 equality assertion failed during metadata inspection, then the audit correctly compared the actual binary32 parameter boundary. This pre-freeze setup correction is retained in SETUP-CORRECTION.json.

Root clarified the original normalized-bin proposal **before freeze and before audio reads**: use only a min-anchored physical ordinal, not normalized54 and not the oracle bipolar normalized readback times540. After finite fallback0 and clamp[−30,24], the tested law is `s=float32(p+30.f); z=float32(s*10.f); b=clamp(floor(double(z)+.5),0,540); Q=float32(-30.+.1*double(b))`, with contraction disabled. Only manual Output is quantized, in both AG modes, before existing float32 makeup. The source table, unity reset and 20 ms double smoother are unchanged. LAW-CORRECTION-BEFORE-FREEZE.json and PLAN-FREEZE.json preserve that choice; no purported shared linear public mapping is claimed.

| Cached neutral stream | New full RR | Old away full RR | New peak | Failed ordinary records |
|---|---:|---:|---:|---:|
| w059-neutral-output-r048000 | 0.0009335238712 | 0.0004413223771 | 9.256973863e-05 | 6/47 |
| w059-neutral-output-r096000 | 0.0009336254494 | 0.000441376634 | 9.256973863e-05 | 6/47 |

The new prospective discovery gate uses ordinary RR **and** peak ≤1e−4. Twelve of 94 original stereo full/level/settled records fail; all original windows and transients are retained. Both rates fail full, level03 all/settled, level04 all/settled and level05 all. At actual +0.2499990463 dB, float32(p+30) loses the small negative offset, z becomes302.5 and Q becomes+0.3 dB; the reference metadata displays+0.2 dB. At actual −1.2500005960 dB, z becomes287.5 and Q becomes−1.2 dB; the reference metadata displays−1.3 dB. Their settled waveform RRs are about0.0115785 and0.0115826, respectively. No gain was inferred from those displays or from audio. The exact −3.75 dB settled case improves to RR≈1.074e−5, but that does not waive other failures.

A conservative IEEE32/table/smoother forward-error diagnostic was frozen beforehand. Even it leaves maximum excess errors8.98e−5–9.12e−5 and thousands of failing settled samples. It is descriptive, not a relaxed pass gate or an inference of vendor arithmetic.

The old ties-away negative control reproduces **all282 old W062 projection records exactly**, including its original peak1e−6 strict predicates. Its original17/94 strong failures and failed10× continuous-comparator requirement remain unchanged. New ordinary metrics for that control do not recast its historical rejection. The continuous comparator is also retained. RESULT.json contains1170 complete stereo/MID/SIDE records across three fixed models and both panels, with zero-energy/defined flags and clipping counts.

All four W055 neutral prefixes pass identically to old away rounding (RR9.42e−7–2.59e−6; peak7.36e−8–2.11e−7). Full pair RRs remain1.52e−5/4.19e−4 at48k and3.89e−5/1.08e−3 at96k; these active scalar residuals remain descriptive and do not alter W055's original verdict. No corrected waveform is saved.

Engineering passes2212 independent Python/C++ binary32 quantizer checks, including every541grid value,540half values,1080immediate float neighbors,46actual event controls and5specials. The private patched core is bit-exact to the mathematical predictor for828000 frames; finite/headroom, raw128 calls,1/37/512-block1024-frame prefixes, fresh-reset repeats, API0 and input/output onset0 pass. These checks establish implementation fidelity, not scientific support.

The minimal candidate.patch is private research evidence and **must not be promoted**. Full248, proper current-main65-node bank/processedOutput/QuickMatch integration, actual native387, ARM, state/UI, hardware CPU and listening are untested; the primary rejection makes further promotion work inappropriate. No vendor loads, production/shared-source edits, Git mutations, device actions, audio FIFO, delay, alignment, resampling, gain/time/phase fit or retained candidate audio occurred. A future independently specified law would need its own preregistration and new fresh evidence; this worker did not search for one.
