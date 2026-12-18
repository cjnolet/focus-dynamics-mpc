# W050: Auto Gain scalar-free discriminator

**The common final wet-scalar relation fails on the cached IDX Live panel in both knees and at both sample rates.** The new determinant test cancels any instantaneous scalar makeup law and scalar smoothing trajectory without fitting them. Its active discrepancy exceeds a conservative float32 arithmetic and blend-state error budget. This is a measured necessary-relation failure, not a sonic fix or identification of the vendor's architecture.

The untouched W038 result remains `INCONCLUSIVE_GUARD_FAILURE`. W050 registered a different algebraic experiment before its new outputs. It does not relax W038's neutral-prefix guard or relabel the old result. No new reference capture was needed.

For matched Manual/Auto inputs, define `dry=(1-blend)*input`, `u=Manual-dry`, and `v=Auto-dry`. A shared wet waveform multiplied by any scalar makes `uL*vR-uR*vL=0`. This computation divides by neither audio nor gain, and fits no gain, delay, phase, blend, or coefficient. Every full waveform and all nine original windows remain represented. The normalized sine is a direction diagnostic, not a perceptual error percentage.

| Pair | Active RMS excess above numerical budget | Active frames above budget | Active normalized-sine RMS |
| --- | ---: | ---: | ---: |
| hard-r048000 | 2.34445952e-06 | 98.363% | 0.114038 |
| soft-r048000 | 1.26039389e-06 | 96.993% | 0.144203 |
| hard-r096000 | 2.02768905e-06 | 97.424% | 0.117090 |
| soft-r096000 | 1.14632149e-06 | 93.926% | 0.149308 |

The prospective robust-rejection condition was active RMS positive excess above `1e-7` and at least 1% of active frames above the derived budget, corroborated at both 48 and 96 kHz for a knee. All four pairs pass their output-headroom guards and reject the relation. Pure-SIDE neutral prefixes have exactly zero determinant. The discrepancy appears once MID drives the dynamics.

The budget includes `16*u32*(|output|+|dry|)` per-channel output arithmetic, propagated through both determinant products. It additionally permits an independently implemented binary32 20 ms blend recurrence with local rounding bound `4*u32` and coefficient/target conversion error, using the geometric sum bound. This is more permissive than the actual double-precision FOCUS blend state. Its registered 36 rate/target programs (11,431,200 updates, 8–192 kHz) all stay inside the bound; the largest observed error uses 12.499% of it. The necessary-relation conclusion is conditional on that stated shared dry-routing class; it does not exclude every arbitrary dry/wet law or undocumented nonlinear stage.

The independent Python target law and actual compiled core amplitude table match bit-for-bit in all 660 Threshold/Output/Knee/Auto Gain checks. Inferring the actual process target from its first gain update differs by at most 1.07e-13. Core validation renders the original eight programs at their actual public inverse controls, keeping all 4,608,000 channel samples in the scores before discarding them. All 108 original forward records pass RR-and-peak ≤1e-4; all 36 invariant records remain within budget. All API latency readbacks are zero. No signal-onset or hardware roundtrip latency measurement is claimed here.

The neutral-prefix decomposition rules out a parameter-rounding explanation on these controls: nominal-real and actual-readback-real target predictions are identical. Exact float-table targets only change the final settled half-second residual by at most one output quantum (`9.313225746e-10`). The original full-prefix startup peak errors remain about `0.73–0.80e-6` at 48 kHz and `1.70–1.87e-6` at 96 kHz, while the settled prefix is essentially exact. This localizes the old neutral guard sensitivity to startup behavior on this panel; it does not prove the vendor's smoother implementation. A static makeup-law retune cannot repair the scalar-free determinant failure.

The mocks pass a strongly arbitrary common scalar gain trajectory, reject an active-only channel/profile change at both rates, and accept a fixed `1e-5` dry coefficient perturbation within the conservative numerical class. A separate auditor imports no experiment, scorer, or DSP helper. It rebuilds the blend using a closed form, redecodes the original raw captures, uses `math.fsum` reductions and dispersed scalar determinant products, and passes 2,688 checks. Its largest scalar discrepancy is 1.93e-11.

One reporting failure is retained. The first completed blend-bound calculation could not serialize a NumPy `int64`, leaving an empty `BLEND-TEST.json`. `REPORTING-CORRECTION-FREEZE.json` and `report_adapter.py` add scalar conversion and a distinct `BLEND-TEST-v2.json`; the original runner, mathematics, gates, empty file and frozen plan remain unchanged. The identical numerical test then completed. This is a reporting correction, not a model or gate fallback.

The remaining explanations include changed active profile/detector behavior, dry/wet routing, or an internal nonlinear stage. Output headroom alone cannot rule out every hidden internal limiter. A future candidate should distinguish these explanations with a globally defined model; a scalar makeup correction alone is insufficient. No active control was fitted, no sample was omitted, and no reference delay was copied into FOCUS.

Only scalar JSON, source, private probe library and hashes are retained. No audio files, output corpus, vendor load, production/index edit, Git operation, device operation, install or restart occurred. This lane has no DSP patch and is ineligible for source promotion. Full248 regression, fresh reference, native387/ARM/state/UI integration, MPC CPU, listening and audible identity remain untested. Root owns any follow-up acceptance and publication.
