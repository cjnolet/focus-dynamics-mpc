# FOCUS Dynamics 0.5.2 Knee tuning

The selected change makes a small, globally bounded adjustment to Knee transitions. A fixed weight of **1/16** moves the existing interpolation toward reciprocal-space behavior, while exact Hard/Soft endpoints keep the original arithmetic. It adds no parameter or staging queue.

All 163 existing reference cases and 2,143 windows were explicitly training and regression data. Four weights were frozen before scoring. Weights 1/16 and 1/32 passed every individual, strict-preservation and aggregate gate; the fixed ranking selected 1/16. Weights 1/4 and 1/8 failed and remain rejected. All 37 fully Soft streams remained bit-identical to the baseline.

The selected model then passed every frozen gate on ten new, once-captured IDX LIVE streams at 44.1, 48, 88.2 and 96 kHz. The design was sealed after training selection, before new predictions and reference captures; its 1% and 1e-6 improvement requirements had already been fixed. Two independent scorers agreed exactly.

| New reference metric | Baseline 0.5.1 | Selected change |
| --- | ---: | ---: |
| Mean relative RMS error, ten target windows | 0.099467412 | 0.098297975 |
| Mean peak error, target windows | 0.019081089 | 0.018951991 |
| Mean relative RMS error, all ten full streams | 0.128299755 | 0.128250973 |
| Mean peak error, all full streams | 0.325823497 | 0.325816641 |

The target waveform residual fell **1.1757%**, exceeding the fixed 1% requirement and the 1e-6 absolute improvement floor. The overall mean relative RMS residual fell about **0.0380%**. These percentages describe residual error, not perceptual similarity. All 29 existing strict records were preserved, and none of the 44 full/post-200-ms comparisons breached its individual bound. All 68 before/after reference latency metadata readings were zero; this was not a new fixed signal-delay measurement.

Some metrics increased within the frozen bounds: 46 of 206 records had any positive RMS or peak delta, including three full-stream records. All are retained in the [scalar report](measurements/2026-12-16-knee-tuning-acceptance.json). The fully Soft guard still exposes a large existing output mismatch: both FOCUS versions peak at 0.99 while IDX peaks at 0.2933. That stream and all limiting samples were kept unchanged. Full sonic identity remains unachieved.

The earlier preload, full-denominator and canonical-bank hypotheses remain rejected, along with the failures in the [earlier development audit](LIVE-COMBINATION-AUDIT-2026-12-16.md). This weight is an empirical incremental correction, not identification of the Waves mechanism. Source and compiled-format verification are tracked in a separate build record after actual checks. This reference test makes no MPC hardware audio/CPU or installation claim. Reference audio and dense evidence remain private and local.

The format checks caught an additional VST3 problem before packaging. Both the preserved 0.5.1 wrapper and the first 0.5.2 wrapper failed 11 wrapper/core records in two fresh streams, with a maximum sample discrepancy of 0.310212. JUCE's float interval arithmetic could represent a selected decimal step a few bits away from the original physical request. Replaying the exact exposed values through CAPI reproduced the VST3 bit for bit; the existing time-varying filter graph can amplify these tiny parameter differences.

The VST3 range now keeps JUCE's original conversion and step-selection decision, then represents the chosen decimal step by its nearest binary32 value. Updated snapped parameters use that same representation in the DSP and exposed state. Framework default readback can still retain small conversion residue within the physical-mapping tolerance. This changes no DSP law, reference request, event frame, acceptance threshold, control ID, range, step count or normalization curve. A frozen private build reproduced the original-request core bit for bit across all 77 streams and 1,655 named windows. Every fresh core prediction also remained bit-identical to the selected model. The seven original fresh sonic inequalities were applied to the immutable baseline-core metrics versus the corrected wrapper; no failed old-wrapper record was waived or overwritten.

The separate [final build record](measurements/2026-12-16-build-0.5.2.json) records final compiled checks and package provenance. The underlying filter sensitivity and the large fully Soft reference mismatch remain research targets. The native MPC adapter has a different continuous parameter conversion; its own checks and limits are recorded separately.

The actual native 0.5.1 and 0.5.2 binaries were also replayed locally on all ten unchanged fresh streams. Both the old-native→new-native comparison and the original baseline-core→new-native comparison pass the same seven scalar inequalities across all 206 records, 44 material checks and ten targets. The native target residual falls **1.17569%**, with no strict or material losses. All 20 native renders are bit-identical to the core at their actual exposed control values; all 20 nominal-control core renders match their frozen predictions exactly.

Native controls remain continuous. Their normalized round-trip can produce slightly different floats from the requested nominal values, and those differences can grow in the stateful DSP. The separate 1e-5 nominal-parity diagnostic still fails 11 full/window records in 0.5.1 and 13 in 0.5.2, involving cases 03/07 and 03/07/09 respectively. These failures remain unwaived: case 07 has a 0.3030 native/nominal peak discrepancy in both versions, and native output still peaks at 0.99 versus IDX’s 0.2933. The [native scalar addendum](measurements/2026-12-16-native-format-acceptance.json) retains every comparison and failure. All 136 native and 68 reference latency metadata readings are zero; this adds no new signal-delay measurement or MPC hardware, CPU or installation claim.

Final wrapper scalar reporting counts 56 positive records versus 46 in the original core score. All 46 original positives remain; the ten extras have only RMS differences of 1.73e-18 to 4.44e-16 and zero peak deltas. The sample arrays are bit-identical. This numerical reduction roundoff changes no acceptance result; both counts remain visible in the final build record.
