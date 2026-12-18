# W003 — fast/deep transition concentration

The registered diagnostic is **supported** on the three rate-specific analogues of the existing Hard/fast multitone program. The prescribed 100 ms windows after input-envelope changes occupy 30% of frames and contain approximately 92.2% of the current E056 waveform-error energy. Those windows contain approximately 49.9% of reference-output energy; transition relative RMS error is still 3.415–3.417 times the prescribed interior-window error after normalization by the corresponding reference energy. These three rates are analogues of one generator, not three independent music programs.

| Rate | Full RR | Transition RR | Interior RR | Transition/interior RR | Share of full error energy |
| --- | ---: | ---: | ---: | ---: | ---: |
| 44.1 kHz | 0.319725 | 0.434502 | 0.127212 | 3.415582 | 92.1981% |
| 48 kHz | 0.319772 | 0.434549 | 0.127238 | 3.415247 | 92.1993% |
| 96 kHz | 0.320159 | 0.435029 | 0.127326 | 3.416654 | 92.2163% |

No clipping is present in these cases. Interior error remains material, so this result does not mean that fixing only the first 100 ms would establish identity. It does prioritize a controlled early-versus-late dynamics discriminator before fitting another steady gain law to the large full-stream error.

The secondary diagnostic uses the original fixed-amplitude four-frequency source in the Manual Auto Gain comparisons. In the predefined late-active window from 1.25 to 1.75 seconds, raw Fourier coefficients at 107, 173, 1411 and 3167 Hz decompose the carrier portion of output-error power into radial magnitude and angular terms. No output is gain-fitted, shifted, aligned, rescaled or rephased.

| Manual case | Full RR | Late-active RR | Error in declared carriers | Radial share of carrier error | Angular share |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hard, Threshold −24 | 0.000003099 | 0.000003098 | 99.9935% | 92.2321% | 7.7679% |
| Hard, Threshold −42 | 0.226654 | 0.018993 | 56.4812% | 72.0066% | 27.9934% |
| Soft, Threshold −24 | 0.040504 | 0.013812 | 94.0623% | 12.8957% | 87.1043% |
| Soft, Threshold −42 | 0.258813 | 0.052528 | 71.6956% | 4.5213% | 95.4787% |

These fractions describe the output error, not its unique DSP cause. A wrong per-band gain magnitude can also change minimum-phase synthesis phase. Filter histories and detector/envelope responses can contribute to transition error. The portion outside the declared carriers is retained explicitly and must not be called missing or omitted error. The Hard −24 case is already a numerical-level strict match; its very small carrier fractions should not drive tuning.

The original generators were inspected before the freeze. The four frequencies are exactly orthogonal over the half-second window, including all positive/negative-frequency cross terms. The source input remains in that declared subspace to the prospectively specified float32 tolerance. Synthetic engineering verifies the signed-frequency Gram matrix (maximum error 6.22e−15), known complex coefficients (maximum error 1.72e−13), complete carrier power identity, and separate pure-radial/pure-angular cases. A separate same-worker implementation using `math.fsum` and scalar trigonometric reductions independently rechecks 17 metric records and all carrier amplitudes/powers; maximum scalar metric difference is 1.14e−13 and carrier difference 1.19e−15.

The experiment reads seven existing current-E056 input/reference/prediction triples one case at a time. It changes no DSP, creates no audio, executes no core render or Waves instance, and does not rerun or erase prior failures. All complete original arrays remain in full metrics. The current source headers match the clean accepted E056 source; old f0/b95 prediction fields are not used. No candidate source was chosen after the diagnostic outcome, as required by the freeze. This worker supplies a measured mechanism constraint and an unexecuted next-oracle proposal, not a sonic improvement or promotion claim.

`PLAN-FREEZE.json` fixes the hypothesis, windows, equations and 37 input/source pins before the first analysis output. `RESULT.json` retains full/selected-window metrics, error-energy shares, clipping counts, fixed carrier measurements and limitations. `AUDIT.json` independently verifies scalar reductions. `NEXT-ORACLE-PROPOSAL.json` proposes a root-owned early/late exact-SIDE experiment; it is not authorized capture payload or additional completed experiment. No new experiment is counted for the engineering/audit/proposal.
