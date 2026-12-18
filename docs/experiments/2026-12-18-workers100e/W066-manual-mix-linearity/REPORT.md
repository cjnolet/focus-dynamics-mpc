# W066: Manual same-Output Mix discriminator

**The shared-wet parallel Mix relation fails with Auto Gain OFF in both knees at both rates.** Every metadata, core/mock, neutral-prefix and headroom guard passes. Combined with W060's Auto Gain ON failure, this rules out an explanation restricted to Auto Gain ON on this fixed source. It does not identify internal filter placement, a compensation mechanism or a unique alternative Mix law.

The frozen relation is unchanged from W060: `y63 = x + b(t)*(y100-x)`, with the known 20 ms blend updated before each sample and reset from unity toward 0.63. Root acquired four new Manual/Output −18/Mix100 streams, paired with the original W038 Manual/Output −18/Mix63 captures. The exact dyadic 375 Hz MID plus Nyquist SIDE input, all other nominal/normalized/actual controls, bounds and nine windows match. Both streams use identical grid Output −18; no makeup law, off-grid Manual scaling, fitted gain, timing, phase, alignment, resampling, clamp or FIFO enters the relation.

| Pair | Full RR | Peak error | Active excess RMS above budget | Active frames above budget |
| --- | ---: | ---: | ---: | ---: |
| Hard 48 kHz | .0519971892 | .0131670596 | .0033894673 | 98.195% |
| Soft 48 kHz | .0435115562 | .0107609675 | .0027999474 | 98.727% |
| Hard 96 kHz | .0520937977 | .0133372048 | .0033673263 | 97.483% |
| Soft 96 kHz | .0435665337 | .0108258120 | .0027739641 | 98.077% |

Every pair exceeds the prospective active stereo rejection gates: positive-excess RMS greater than 1e−6 and at least 1% of active frames above the fixed numerical budget. Every neutral prefix has zero above-budget frames and zero positive excess. Raw prefix peaks are 3.42e−7 at 48 kHz and 8.14e−7 at 96 kHz. Every actual output and raw prediction remains below .9; the highest magnitude is .116757915. All .989999/.99 clipping and unexpected prediction-ceiling counts are zero.

The budget is the exact pinned W060 budget, including all additive float32 route terms and cancellation against input, propagated full-wet output error, and the conservative geometric bound for independently rounded float32 blend state/target/coefficient. W060's four required 48/96 kHz × .63/1 binary32 state checks remain pinned and unchanged. No error allowance was selected from the new reference outputs.

All four-second raw waveforms and all nine original windows remain in the 108 stereo/MID/SIDE records: 16 strict, 92 nonstrict and four zero-energy MID-prefix flags. These are overlapping reductions of four paired programs. SIDE alone does not meet a consistent two-knee/two-rate rejection, so the formal claim concerns active stereo. No samples or clipped regions were omitted. These transformed-reference scores are not FOCUS waveform acceptance and RR is not a perceptual similarity percentage.

Before capture, eight current-core streams passed every relation budget and ordinary strict RR/peak check over 4,608,000 channel samples. Maximum full RR is 2.44e−8; maximum full peak error is 7.15e−9. All 18,000 scoped core calls and zero API-latency checks pass. The nonlinear shared-wet positive mock passes, the fixed active-only Mix-dependent filtered-profile negative mock rejects both knees/rates, and a wrong normalized readback is rejected. Root then completed one mandatory cached uint32-exact validation followed by exactly four once-only streams, with exact component/control readbacks, finite full shapes, zero reported API latency and casewise transient-input cleanup.

The additive audit was frozen before new outputs. It imports no experiment, scorer, generator or DSP helper, reads the original retained input, reconstructs the blend in closed form, restates the same bound and recomputes 36 full/prefix/active stereo/MID/SIDE records with `math.fsum`. Every audited strict/robust decision matches; maximum scalar difference is 5.97e−12. It is a focused numerical audit, not another vendor render or a separate DSP implementation.

`RESULT.json` is byte-identical to root's frozen `oracle10-manual-mix-linearity/REFERENCE-RESULT.json`; raw references and their provenance remain root-owned and private. `PLAN-FREEZE.json`, `ROOT-READY-REQUEST.json`, `ENGINEERING.json`, `AUDIT-FREEZE.json`, `AUDIT.json` and `FINAL-PINS.json` preserve the protocol and evidence. W038/W055/W060/W064 verdicts remain unchanged.

No candidate DSP, development qualification, production correction, full248, native387/ARM/state/UI, hardware CPU, listening or audible identity is claimed. API latency is distinct from causal envelope/filter phase and host/hardware roundtrip latency. The worker made no vendor load, source/shared-checkout/Git/device change, subagent call or saved candidate audio; only its assigned lane was written. Root alone acquired the authorized private references. A later model would require a separate prospective task and freeze.
