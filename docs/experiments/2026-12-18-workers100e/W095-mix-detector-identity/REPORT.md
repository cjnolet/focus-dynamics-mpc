# W095 — Mix-scaled detector excitation

**Rejected.** One fixed upstream detector-input law worsens the34-target ABS mean by16.001089% and RR by26.294785%. It has0 strict losses,526 material records and increased unexpected clipping in12 streams. No model retune or fallback occurred; full248 and further native/ARM qualification are skipped.

The new independent Mix state resets to1 and follows the existing20ms event-sample recurrence toward sanitized Mix/100. Each analysis filter receives `m*MID`; rectification, envelopes, Threshold/Knee/curve, band gains, E056 shelves, master, original outer dry/wet blend and limiter stay unchanged. Bypass does not enter the new Mix state. This differs from previous effective-gain/pole/section-output Mix studies, which preserved detector independence. Five exact source replacements affect isolated dynamics.hpp only; all7 other headers and the CABI transport match scientific E056. There are no fitted constants, added audio/control staging queues, alignment, gain/time/phase fits, resampling or extra resets. The scoped prior-report/patch review is retained in NOVELTY.json.

| Full-stream mean | E056 | W095 |
| --- | ---: | ---: |
| Target ABS | 0.0275604228516 | 0.0319703906875 |
| Target RR | 0.0857542005389 | 0.108303083265 |
| Target peak | 0.512783602947 | 0.534082046792 |
| Panel ABS | 0.0203749006047 | 0.0233423489766 |
| Panel RR | 0.0914343297974 | 0.106909622644 |
| Panel peak | 0.366758645201 | 0.380875828822 |

The pre-frozen51-stream panel preserves2072 original named records plus2 supplemental aliases and51 full records:2125 overlapping records. All44 zero-reference flags and655 positive-delta records remain. Both.989999 and legacy.99 clip conventions are retained;24 entries describe12 streams. Full waveforms and all original windows remain, including clipped samples. Macro means never waive regression failures.

The16 cached diagnostic streams cover Manual/Auto × Hard/Soft ×48/96kHz at Mix63 and100. All8 Mix100 controls are bit-exact. Mix63 results:

| Probe | E056 RR | W095 RR |
| --- | ---: | ---: |
| Auto 48000 | 0.114228289 | 0.123801782 |
| Auto 48000 | 0.104946434 | 0.104827894 |
| Auto 96000 | 0.115717725 | 0.125745961 |
| Auto 96000 | 0.105467093 | 0.105579561 |
| Manual 48000 | 0.0540240802 | 0.0564484032 |
| Manual 48000 | 0.0450655726 | 0.0446001911 |
| Manual 96000 | 0.0545100341 | 0.0570905928 |
| Manual 96000 | 0.0452339679 | 0.0448369852 |

This rejects the one fixed detector-excitation law; it does not establish that all Mix-dependent detector behavior is absent, identify vendor architecture or supply a production correction.

Engineering passes24576 independent Mix recurrence checks (max error1.11022e-16, budget8epsilon*(sampleIndex+1)),393216 separate analysis/envelope replays,417792 finite/domain checks,12 block comparisons,12 reset/reproducibility checks,6 empty calls,6 event-sample response checks and6 active impulse onset17/API0 checks across8/44.1/48/88.2/96/192kHz. Actual fullwet identity passes14 cached streams/5793774 channel samples including Bypass. `nm -gU` exports exactly five CABI functions, preventing accidental C++ cross-library symbol sharing. The same-worker standard-library saved-scalar/source audit reproduces all gates and means (max fsum difference1.38778e-17); it is not a separate reference renderer or independent reviewer.

The original frozen run completed engineering/fullwet/51-stream science, then stopped in its optional diagnostic lookup because W066's precapture metadata lacks the later reference100 path. DIAGNOSTIC-SETUP-CORRECTION-FREEZE.json retains that KeyError and the completed scientific rejection. Additive diagnostic_v2.py joins the exact unchanged root oracle10 acquisition by case name. The corrected diagnostic completes all16 streams; no scientific source, controls, gates, windows, reference or candidate was changed.

Only this lane was written. No Waves load, new reference, source/main/Git/device change, subagent, saved candidate audio or full output corpus. Main's5315 QuickMatch and387-parameter wrapper remain untouched. API/onset0 does not measure hardware roundtrip or eliminate causal analysis/envelope phase. Fresh/native387/ARM/state/UI/hardwareCPU/listening and audible identity remain untested; no promotion is requested.
