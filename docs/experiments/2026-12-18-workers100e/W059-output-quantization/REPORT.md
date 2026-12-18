# W059: hidden manual Output quantization

**The fixed 0.1 dB Output-knob law is supported on all four cached W055 neutral prefixes.** This identifies a promising control rule, not a qualified DSP correction. W055 and W038 retain their original verdicts and gates.

The sole primary hypothesis rounds the actual float32 Output control to nearest 0.1 dB, with exact ties away from zero, **before** adding the existing float32 Auto Gain makeup. The existing amplitude table, unity reset and 20 ms gain smoother remain unchanged. No coefficient, gain, delay, alignment or phase is inferred from audio. The hypothesis was supplied by root after the W055 result; the exact law, comparator, data, order and gates were frozen before these new calculations.

| Cached W055 pair | Continuous prefix RR | Quantized prefix RR | Quantized prefix peak | Quantized full RR |
| --- | ---: | ---: | ---: | ---: |
| Hard 48 kHz | .005462537 | 1.33718e-6 | 1.00583e-7 | 1.51845e-5 |
| Soft 48 kHz | .003893426 | 9.42219e-7 | 7.35745e-8 | .000418664 |
| Hard 96 kHz | .005462407 | 2.59299e-6 | 2.11410e-7 | 3.89403e-5 |
| Soft 96 kHz | .003893237 | 2.17118e-6 | 1.69501e-7 | .001082817 |

All four primary prefixes meet the original RR ≤1e-4 and peak ≤1e-6 bounds, improve RR by over 99.94%, and pass full-waveform headroom. Final half-second prefix peaks are 4.65661e-10. Active Soft residuals remain; these data do not establish a common full-wet scalar or a unique vendor architecture.

The source-derived Hard manual target becomes −9 dB → 0.354813396931; Auto remains −18 + 9.049180984497 dB → 0.356828093529. Soft manual becomes float32(−8.4 dB) → 0.380189418793; Auto remains −18 + 9.565217018127 dB → 0.378669977188. These are table/arithmetic predictions, not measured gain fits.

The prospectively declared diagnostic that rounds the **combined** Output-plus-makeup target fails to explain the W055 prefixes. It also worsens W038 neutral prefixes to RR about .00156–.00211. The primary law leaves W038 exactly unchanged because its Output is already −18 dB; every original W038 record is reproduced exactly, including its 96 kHz guard failures and active disagreements. All 648 full/named stereo/MID/SIDE records across the two panels and three fixed models are retained, with every full frame, clipping count and zero-energy flag.

Engineering passes 64 fixed target programs: Python/C++ targets match float32 bits for all three models; actual compiled process-target extraction differs by at most 9.02e-14. Eight shared-wet mathematical streams pass the primary predictor, the continuous-control negative comparator detects the off-grid error, and a fixed active waveform perturbation is detected at both rates. This is a small identification check, not a new complete core/native qualification.

ROOT-READY-REQUEST.json supplies two prospective neutral pure-SIDE streams at 48/96 kHz, each with 23 ordered 250 ms Output segments covering both signs, extremes, near-grid values and exact public ties. Generator/schema checks pass with casewise temporary cleanup. A preserved preparation failure found that nominal negative quarter-dB ties were not exact after public inverse conversion. The additive correction retains all original 21 levels and appends exact −3.75/+0.75 ties before any capture. No scientific law or gate changed. High-gain startup can independently challenge the strict peak guard; that risk is recorded without relaxing it.

Capture is pending root. Worker reference loads/calls, retained generated audio, production/Git/device edits and deployments are all zero. No production patch, full248, fresh reference, native387/ARM/state/UI, CPU, listening or audible-identity acceptance is claimed. No added delay/FIFO or new latency measurement is involved.
