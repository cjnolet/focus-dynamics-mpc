# W044 — modulation error direction

The frozen excess-model-modulation hypothesis is **not supported**. Hard/Speed 1 modulation-bin error is 77.6098% radial, passing the first 75% gate, but only 44.2648% of that radial energy occurs where current E056 magnitude exceeds the reference, failing the second 75% gate. The remaining 55.7352% is model deficit. Both directions are substantial; this does not justify a uniform modulation-amplitude correction.

The four matched pairs use every one of W037’s 63 declared ±2/4 kHz modulation bins. Percentages below retain the full raw late differential SIDE error as the first denominator; radial/angular and excess/deficit percentages use their explicitly labeled projected denominators.

| Knee | Speed | Modulation error / raw error | Radial / modulation error | Excess / radial | Deficit / radial | Modulation error RMS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hard | 1 | 73.902413% | 77.609778% | 44.264767% | 55.735233% | 1.06664074e-06 |
| Hard | 25 | 16.905593% | 81.304947% | 29.505848% | 70.494152% | 1.60048544e-07 |
| Soft | 1 | 1.723483% | 75.536537% | 47.326608% | 52.673392% | 8.83312163e-07 |
| Soft | 25 | 0.041176% | 73.142025% | 41.370191% | 58.629809% | 1.31691828e-07 |

All four modulation-group errors exceed the frozen 1e−8 RMS physical diagnostic floor, and every original W037 differential MID/pre-probe guard passes. None of the other three pairs passes both numerical gates either; only Hard/Speed 1 is the registered primary. Every input, E056 and reference coefficient is above the inherited 1e−12 phase-definition floor. No per-bin error was omitted when below the separate 1e−8 RMS diagnostic floor. This floor is not a measured noise distribution; no repeat-capture variance is available.

| Knee | Speed | Modulation radial excess power | Modulation radial deficit power | Excess / deficit bin count | Bins below 1e−8 error RMS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hard | 1 | 3.90850753135e-13 | 4.92133123381e-13 | 38 / 25 | 16 / 63 |
| Hard | 25 | 6.14509390777e-15 | 1.46816042995e-14 | 38 / 25 | 45 / 63 |
| Soft | 1 | 2.78927201002e-13 | 3.10439360277e-13 | 36 / 27 | 18 / 63 |
| Soft | 25 | 5.24773807966e-15 | 7.43709124979e-15 | 37 / 26 | 46 / 63 |

Counts do not determine energy direction: Hard/Speed 1 has 38 excess bins and 25 deficit bins while deficit accounts for more radial energy. Its projected modulation error power is 1.1377224658443e−12, comprising radial 8.82983876516115e−13 and angular 2.54738589328185e−13. These terms sum to the complex-coefficient error without fitting a phase.

The complete 16-carrier, 63-modulation and 79-bin union tables remain in `RESULT.json`, with exact signed magnitude differences, radial/angular powers, excess/deficit/equality partitions, phase/zero/floor/undefined-ratio flags, and all 316 frequency rows. The four predeclared contrasts also retain every group’s power and share difference. Their modulation-error power ratios are:

| Contrast (left / right) | Modulation error-power ratio |
| --- | ---: |
| hard_speed1_minus25 | 44.4153285044 |
| soft_speed1_minus25 | 44.9894590447 |
| speed1_hard_minussoft | 1.45816917394 |
| speed25_hard_minussoft | 1.47701805977 |

Quantized INPUT spurs remain in the analysis: total late SIDE power 4.768394319398794e−7; outside-carrier power 1.955942650778162e−11; declared modulation-bin power 1.0572616602580227e−13. Model modulation-bin power is below reference modulation-bin power in all four pairs, but this descriptive observation is not the primary statistic. Energy at these frequencies does not establish a pure LTI transfer, a pure modulation origin or a vendor implementation.

The raw window is the original absolute frame interval [67200,115200), 1.4–2.4 seconds at 48 kHz. For each bin, c(f)=2/N Σ d[n] exp(−i2πfn/48000), using the exact matched probe-minus-MID-only differential SIDE. Error is ½|F−R|²; radial is ½(|F|−|R|)²; angular is 2|F||R|sin²(arg(F·conj(R))/2). Excess radial power sums the radial term only where |F|>|R|, with deficit and equality retained separately. There is no waveform rescaling, gain/time/phase fit, replacement window, taper, resampling, alignment or omitted clipped sample.

Engineering passed. Independent synthetic complex fixtures exercise pure radial, pure angular, mixed, excess/deficit/equality and zero/undefined cases plus 75% boundaries. A separate scalar trigonometry/`math.fsum` raw Fourier auditor verifies all 948 input/reference/E056 coefficients (maximum complex difference 1.94124672079e-15) and radial/angular/excess powers (maximum difference 2.74972930189e-24). The four permitted immutable E056 probe rerenders match W037 full output hashes exactly; pinned all-zero model control SIDE establishes their differential. Reference subtraction independently reads both raw matched streams. Fresh cores, actual exposed controls, raw128/final-residual calls and API zero are preserved. Each model output was discarded after its pair; no derived audio/dense vectors were saved.

W037’s original 88 stereo, 40 differential SIDE and 40 output MID records are unchanged and preserved through the pinned original result and final seal. All eight full stereo records continue to fail the joint 1e−4 RR/peak strict diagnostic. This followup changes no model, full metric or acceptance decision. It is a completed negative mechanism diagnostic on seen data, not a development/promotion candidate, fresh acceptance, listening/native387/ARM/state/UI or hardware test. No plugin load, reference capture, production/source/Git/device change occurred.

The parent’s pre-execution transport-disconnect notice is recorded in `PLAN-FREEZE.json`; there was no prior W044 scientific output or running process to overwrite. The same worker and single experiment continued. Original `SCALAR-RESULT.json` remains unchanged; final `RESULT.json` adds only the engineering audit and coverage classification.

Plan SHA-256: `f83e0b8ad417b77c7dae38b65ab924a06b5fbee757ec200003690ac22c2d7a9b`.
