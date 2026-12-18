# W037 — steady SIDE spectrum

The prospectively frozen broad angular-dominance hypothesis is **not supported**. Only one of four Hard/Soft × Speed 1/25 pairs passes all three registered gates; at least three were required. Every differential interpretation guard passes. This is a completed mechanism experiment with a negative primary scientific outcome and passing engineering, without a DSP candidate or promotion claim.

The persistent late mismatch has different distributions at these fixed controls. Hard/Speed 1 has mostly outside-carrier error, much of it in the predeclared modulation bins. Hard/Speed 25 has predominantly angular carrier error. Both Soft pairs retain substantial radial magnitude error along with angular error. A universal phase correction is therefore not justified by this experiment.

| Knee | Nominal Speed | Late SIDE RR | Late SIDE absolute RMS | Error in 16 carriers | Radial share within carrier error | Angular share within carrier error | Primary pair passes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Hard | 1 | 0.00825801337 | 1.24076307e−6 | 7.538331% | 19.001783% | 80.998217% | No |
| Hard | 25 | 0.00256982097 | 3.89257081e−7 | 82.659245% | 13.004162% | 86.995838% | Yes |
| Soft | 1 | 0.04482921343 | 6.72838256e−6 | 97.634296% | 50.065035% | 49.934965% | No |
| Soft | 25 | 0.04292606470 | 6.48986535e−6 | 99.955201% | 57.586999% | 42.413001% | No |

Each pair's carrier error RMS exceeds the frozen physical floor of 1e−8. Hard/Speed 1 fails the requirement that carriers contain at least half of total late SIDE error power. Both Soft pairs fail the requirement that angular error contain at least 75% of carrier error power. Thresholds were frozen before any W037 current-model output or new reference acquisition; no replacement window, gate or frequency subset was selected after the outcome.

| Knee | Speed | Error outside carriers | Error in declared ±2/4 kHz modulation bins | Error outside carriers and declared modulation bins |
| --- | ---: | ---: | ---: | ---: |
| Hard | 1 | 92.461669% | 73.902413% | 18.559256% |
| Hard | 25 | 17.340755% | 16.905593% | 0.435162% |
| Soft | 1 | 2.365704% | 1.723483% | 0.642221% |
| Soft | 25 | 0.044799% | 0.041176% | 0.003623% |

Those percentages use the complete late differential SIDE waveform error as denominator. All 16 carriers and 63 distinct predeclared modulation bins remain in the scalar record. For real signals the sideband rule is `abs(fc + offset)` for offsets −4000, −2000, +2000 and +4000 Hz, retained only strictly between DC and 24 kHz. Every signed origin is recorded; out-of-Nyquist bins are not aliased into range.

The quantized input itself contains spurs. Its late SIDE total power is 4.76839431940e−7, of which 1.95594265078e−11 is outside the 16 carriers; 1.05726166026e−13 lies in the declared modulation bins. These components are retained. Error concentrated at a modulation frequency does not alone prove a particular internal modulation mechanism, and `Y_SIDE/X_SIDE` is descriptive rather than proof of a pure LTI transfer. No input or output was rescaled to remove these components.

The measured Soft magnitude discrepancy is visible directly in the declared carrier coefficients. At Soft/Speed 25 and 2467 Hz, reference `|Y_SIDE/X_SIDE|` is 0.198845103479 and current E056 is 0.181498830398; their measured phase difference is −1.82168952816 degrees. At 419 Hz the corresponding magnitudes are 0.180425004498 and 0.163301442797, with phase difference +1.95167028374 degrees. These are examples drawn from the complete retained carrier table, without fitted gains or rephasing. Magnitude-law errors can also change minimum-phase synthesis phase; this experiment does not identify which internal state or model caused the differences.

The source is the root-authorized eight-stream 48 kHz program: 2.6 seconds; quantized .25-amplitude 1 kHz MID from 0.2 through 2.4 seconds; the matched probe adds sixteen equal-amplitude 1/4096 SIDE sinusoids from 1.0 through 2.4 seconds with fixed Schroeder phases. MID and the composite SIDE sum are separately rounded with `rint(value*65536)/65536`, then stored as binary32. Control and probe have exact MID32 bits, MID64 values and specified SIDE64 values; positive zeros and `.npy`/`.f32` identity pass. Threshold is −42, Auto Gain Manual, nominal Output −12, Mix 100, Priority Off and Tilt 0. Actual exposed Speed 25 is 24.999996185302734 and Output is −11.999999046325684, as prospectively frozen.

Analysis uses the original absolute sample indices `[67200,115200)`, exactly 1.4–2.4 seconds. The raw coefficient is `c(f)=2/N sum(y[n] exp(-i2πfn/48000))`. A complete second and distinct positive/negative integer-frequency bins give exact mathematical sine/cosine orthogonality. For each carrier, `.5*|cCurrent−cReference|²` is split into `.5*(|cCurrent|−|cReference|)²` and `2*|cCurrent|*|cReference|*sin²(phaseDifference/2)`. Their identity and the residual outside the measured subspaces are checked numerically. No taper, time shift, gain/phase fit, resampling, audio FIFO, extra preroll or clipped-sample omission is used.

Full stereo results remain material:

| Knee | Speed | Control full RR | Probe full RR | Full peak error, both streams |
| --- | ---: | ---: | ---: | ---: |
| Hard | 1 | 0.549336436390 | 0.548945354587 | 0.0617624326842 |
| Hard | 25 | 0.311569332200 | 0.311431823722 | 0.0437579322606 |
| Soft | 1 | 0.523582853567 | 0.523152861939 | 0.0576750957407 |
| Soft | 25 | 0.310399702433 | 0.310233592286 | 0.0366674996912 |

All eight full-stream stereo records fail the ordinary joint RR/peak 1e−4 strict flag. All 88 primary/named stereo records remain, including the eight original named `full` aliases; only the eight silence records pass strict. All 40 differential SIDE window records and 40 output MID window records remain too. Unexpected clipped channel-sample counts at both .989999 and .99 conventions are zero in every stream. The maximum reference and current output MID probe/control perturbation is 4.656612873077393e−10 in every pair, below the mandatory 1e−8 guard; pre-probe stereo differences are exactly zero.

Reference normalized readbacks and before/after API latency are validated for all eight streams, with API latency zero. All eight current E056 raw128/final-residual streams are bit-exact to fresh-core block37 streams. MID first nonzero output is sample 9601 and probe SIDE first nonzero output is sample 48001 for both implementations, matching the generated source's first nonzero samples rather than introducing a measured signal delay. Exact and 1e−8 tail/onset indices are retained separately; subnormal tails are not trimmed. This is the frozen unscoped CAPI processing context, not actual-native denormal or host-format acceptance.

Synthetic checks passed before the scientific freeze: all 79 measured bins recover known complex coefficients with maximum error 1.68149e−14, and independent scalar trigonometry/`math.fsum` agrees within 8.29777e−15. Pure radial/angular cases, power identities, gate boundaries and strict JSON pass. A separately frozen audit rerenders the same immutable current source and independently checks all 88 stereo metrics with scalar `math.fsum` (maximum difference 1.70975e−14), plus 192 carrier coefficients (maximum complex difference 1.94125e−15) and radial/angular powers (maximum difference 1.45403e−24). Casewise temporary schema tests clean every success and an intentional failure. The system Python lacked NumPy in the first pre-freeze engineering attempt; that import-only setup error is preserved in `SETUP-CORRECTION.json`, and the existing project interpreter completed the tests without environment changes.

Root alone captured eight new reference streams once, after its one mandatory cached validation passed raw uint32 identity and API zero. All acquired data are now seen mechanism data. Root's inherited `ORACLE05` preparation stdout label is cosmetic; actual directory `oracle06-steady-side-spectrum`, budget, W037 proposal and pins agree. No payload/model edits or recaptures were made. The worker made no Waves calls and saved no derived audio or dense vectors. Only root retains the authorized private inputs/reference outputs.

`ORACLE-PROPOSAL-FREEZE.json` is pinned at `a9bc085636940ff4af4ab344cc475c760a869663694cf0c960b534c67ef2ba0f`. `REFERENCE-RESULT.json` is the untouched frozen analyzer output; `RESULT.json` adds only audited coverage, outcome classification, summaries and root acquisition pins. Compact scalar keys ending `1e8`/`1e12` refer to the explicitly documented 1e−8/1e−12 thresholds. The earlier `READY.json` checkpoint is retained. All source/library/capture pins are reverified before sealing.

Coverage is one fixed 48 kHz MID/probe family and four constant Knee/Speed controls, with one acquisition per stream. There is no repeat-capture variance estimate, music/listening test, fitted candidate, fresh acceptance, native387/ARM/state/UI/hardware or vendor-architecture claim. No DSP, production source, Git/index, device, SDK or installed plugin was changed. Main's wrapper/docs advanced during capture; frozen scientific source 24b/E056 remains hash-identical. This measured constraint supports separate treatment of Hard/fast modulation-bin error and Soft magnitude/phase residual; it does not claim they are uniquely separable DSP causes or that a remedy is accepted.
