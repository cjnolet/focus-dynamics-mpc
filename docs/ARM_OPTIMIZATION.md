# ARM backend applicability

[DSP Lab's optional CMSIS-DSP backend](https://github.com/freqheads/dsp-lab/blob/main/docs/CMSIS_DSP.md)
implements double DF2T block cascades and float elementwise multiplication.
Portable defaults remain unchanged. The shared backend guide documents build
flags, arithmetic choices and measured limits. Both Focus formats continue to
share `focus::Dynamics`.

Building DSP Lab with `DSP_LAB_BUILD_CMSIS_NEON=ON` makes a backend available to
explicit consumers. It does **not** redirect Focus's existing filters to that
backend. Focus has no new CMSIS runtime switch or dependency pin in this study.

| Focus work | Applicability |
| --- | --- |
| Analysis crossovers | Existing grouped direct-form-I arithmetic, two complementary branches and state histories. The new DF2T kernel has a different recurrence/state contract. Do not substitute it as a behavior-preserving refactor. |
| Dynamic shelves | Custom roots and coefficients can change every sample. A block cascade with fixed coefficients cannot replace them by freezing or decimating their updates. |
| Spectrum FFT | Possible future independent backend. Requires explicit packing, scaling and scratch-buffer ownership. Off and Freeze must continue performing no FFT work; Off must retain its buffer-reclamation behavior. |
| Window/gain multiplications | A separate block call can add memory passes or temporary storage compared to the current fused loops. Benchmark the complete consumer before using it. |

The MPC XL Cortex-A55 supports NEON. Focus's prior inspected ARM64 build already
contains FP64/FP32 vector instructions; adding a library is not the same as
enabling previously unavailable CPU extensions. SVE/SME and Cortex-M MVE are not
applicable to this processor.

The earlier standalone CMSIS prototype's approximately 30% reduction in elapsed
time is not a Focus performance result. Follow-up Mac measurements through the
shared API favored portable fused filtering over CMSIS; multiplication also did
not benefit from CMSIS in that screen. A deployable Focus optimization needs
an applicable kernel, complete audio/observer and wrapper checks, followed by
matched-control target profiling. Keep sample positions fixed and measure
latency separately. Do not infer waveform identity from a checksum or infer
MPC CPU savings from an Apple ARM benchmark.

The backend remains optional. Its availability does not qualify a change to
Focus's filter recurrence or arithmetic. This guide enables no runtime backend
or dependency update, and changes no control IDs, state, programs, UI resources,
bands, coefficient cadence or signal latency.
