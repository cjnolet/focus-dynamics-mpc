# W055: same-source full-wet equal-target Auto Gain discriminator

**Inconclusive: all four frozen neutral-prefix guards fail.** The full-wet shared-waveform hypothesis is neither accepted nor cleanly falsified under this registered protocol. Every original score and guard remains unchanged; no makeup law, Output control, window or tolerance was adjusted after capture. There is no DSP patch or promotion.

Root captured the exact original W038 dyadic 375 Hz MID plus Nyquist SIDE source, with Priority +6 dB, Tilt −1.3 dB, Bell 2309 Hz and Speed 23 ms. Mix is fixed to 100%. Auto Output is −18 dB. Manual Output was chosen before any new reference from the pre-existing float32 Threshold/Knee makeup law. Hard table targets match exactly. Soft's public normalized Output roundtrip leaves one target quantum (relative 1.57405e−7); the frozen known-control smoother-ratio correction accounts for it without estimating gain from audio. Separate uncorrected pair scores remain in the root result.

| Pair | Full RR | Full peak error | Prefix RR | Prefix peak error |
| --- | ---: | ---: | ---: | ---: |
| hard-r048000 | 0.005606998 | 0.000519633293 | 0.005462537 | 3.14791687e-05 |
| soft-r048000 | 0.003996885 | 0.000225204974 | 0.003893426 | 2.37417407e-05 |
| hard-r096000 | 0.005606659 | 0.000541932881 | 0.005462407 | 3.14791687e-05 |
| soft-r096000 | 0.004117736 | 0.000231016427 | 0.003893237 | 2.37417407e-05 |

The frozen prefix limit is RR ≤1e−4 and peak ≤1e−6. All four prefixes fail both quantities. All four complete-waveform headroom guards pass. These prefix errors are orders of magnitude above the encoded Soft target quantum, but W055 does not change its target law or infer a unique cause. Root proposed hidden 0.1 dB Output quantization as a **new, untested follow-up hypothesis**. Its numerical evaluation belongs to a separately frozen experiment; no such rescoring is presented here.

Before capture, eight current-core streams covered 4,608,000 channel samples and all 108 corrected records passed strict RR-and-peak ≤1e−4. Maximum full RR was 4.07226e−8 and maximum peak 3.72529e−9. All 18,000 denormal scopes restored state and every reported API latency was zero. A shared nonlinear wet-path positive mock passed; the fixed active upstream/profile negative mock was detected at both rates. A deliberately incorrect normalized control readback was rejected. These checks validate the discriminator implementation, not the vendor hypothesis.

Root first invoked the driver with an inadequate 10-second shell timeout. Its cached validation host was interrupted before preflight/output, and no new scientific stream was attempted. Root retained oracle08-fullwet-equal-target/ROOT-TIMEOUT-RESULT.json and confirmed the child exited. A new attempt2 directory used adequate runtime, completed one cached uint32-exact validation and then the eight new streams once, with unchanged scientific source/data/gates. Each input was generated in a root-owned TemporaryDirectory and cleaned before the next case. Only root-authorized raw references and provenance remain.

The completed reference result retains all 108 corrected plus 108 raw-pair full/named stereo/MID/SIDE records, full frames, clipping counts and zero-energy flags. An additive standard-library auditor imports no DSP/scorer/NumPy helper. It independently recomputes all eight full/prefix stereo reductions using closed-form known control states, float32 rounding and math.fsum, reproducing every failed prefix guard and the formal verdict. It does not claim separate recomputation of every named projection. All eight captured input hashes equal the pre-capture core/source hashes.

This is one distinct identification experiment, not a vendor architecture claim. Passing or failing this registered relation would constrain only this source and routing class; the actual guard failure blocks that interpretation. Earlier W038/W050/W053 findings remain untouched. Full248, native387/ARM/state/UI, hardware CPU, listening and audible identity are not tested here. All reported API latencies are zero; no new first-signal/hardware-roundtrip latency measurement is made and no audio delay/FIFO/alignment is added. The worker loaded no vendor plugin, retained no input/candidate audio and changed no production, Git or device state. Root alone owns acquisition and any further acceptance.
