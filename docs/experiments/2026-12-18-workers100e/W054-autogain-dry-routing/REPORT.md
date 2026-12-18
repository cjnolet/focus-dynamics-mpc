# W054: manual Output after Mix does not explain the Auto Gain departure

**The fixed common-wet model with manual Output after Mix and Auto Gain affecting only wet is rejected in both knees at both 48 and 96 kHz.** This is a completed routing discriminator, not a sonic correction. It needs no additional capture: the cached W038 programs use actual Output −18 dB, so the proposed dry coefficient differs substantially from W050's unscaled dry coefficient.

The prospective model is `Manual=g*((1-b)*input+b*wet)` and `Auto=g*((1-b)*input+b*a*wet)`, where `a` may be any instantaneous scalar. Subtracting the shared dry term `g*(1-b)*input` makes the two stereo vectors collinear if that model holds. Their determinant therefore vanishes without estimating any gain, envelope, delay, phase, wet waveform or coefficient. The exact existing float32 target/table and actual exposed controls define the unity-reset 20 ms manual gain and Mix states. All nine original windows and every full-stream frame remain in the determinant scores.

| Cached pair | Active RMS excess above budget | Active frames beyond budget | Maximum numerical budget |
| --- | ---: | ---: | ---: |
| Hard 48 kHz | 1.04335406e−4 | 99.136% | 1.15445e−7 |
| Soft 48 kHz | 7.56079353e−5 | 99.973% | 1.08923e−7 |
| Hard 96 kHz | 9.19422477e−5 | 99.133% | 2.06794e−7 |
| Soft 96 kHz | 6.95709062e−5 | 99.990% | 1.72437e−7 |

The frozen robust-rejection condition is active positive-excess RMS above `1e−7` and at least 1% of active frames beyond the derived budget, corroborated at both rates for a knee. Every pair also passes its full-output headroom guard; all reference clipping counts at both ≥.989999 and ≥.99 are zero. The determinant has squared-amplitude units. Its normalized-sine descriptor is not a perceptual-similarity percentage.

The numerical budget permits independent binary32 gain and blend recurrences, including conservative roundoff/stagnation bounds, beyond the actual binary64 core states. With `c=g*(1-b)`, the dry-coefficient uncertainty is `|1-b|*delta_g+|g|*delta_b+delta_g*delta_b`. The determinant's shared-dry uncertainty is linear in `c`; there is no additional quadratic dry error. Channel output arithmetic and determinant-product roundoff are included separately. No bound was selected from the measured discrepancy.

Four synthetic positive pairs implement this exact routing with a common nonlinear stereo vector and arbitrary time-varying scalar gain; all fit the budget. Four fixed unscaled-dry negative pairs reject in the active window, establishing identifiability. Eight actual current-core streams provide a separate known-unscaled-dry negative control: all four pairs reject the proposed post-Mix-Output relation as expected from the current source. All eight raw output hashes are bit-identical to W050's corresponding core outputs. Complete core coverage is 4,608,000 channel samples, processed in original 128-frame calls with actual exposed controls and scoped floating-point mode. All observed API latencies are zero; no added audio latency is introduced or signal-onset/hardware latency measurement claimed.

A separate calculation uses closed-form gain/blend states and `math.fsum` reductions for all 36 reference window records. Its 288 scalar/decision checks pass, with maximum difference 2.29e−16. The determinant and budget function are shared, so this is an independent control-state/reduction check, not a fully independent scorer or DSP implementation.

Together, W050 and W054 exclude the two tested standard shared-dry placements under their stated common-wet/scalar assumptions. This does not identify the vendor architecture: active-dependent profile/detector behavior, another dry-routing law or an internal nonlinear stage remain possible. The pure-SIDE prefix is collinear and cannot alone identify the dry coefficient. W053's separate whole-output Auto Gain hypothesis is outside this experiment. W038's original inconclusive guard-failure verdict remains unchanged.

Two execution issues are retained in `SETUP-NOTE.json`: the system Python lacked NumPy before freezing; the existing Focus virtual environment resolved that without installation. The first scientific execution was accidentally limited to one second and terminated before any scalar artifact was written; the identical frozen runner completed with a 60-second limit in three seconds. No source, hypothesis, gate or case was changed, and interrupted in-memory work is not counted as completed coverage.

This lane contains source, scalar JSON, reports and hashes only. Generated inputs and mock/core arrays were discarded pairwise; no audio file or output corpus was saved. There was no vendor load, new reference capture, source/Git/index/device change, installation or restart. No DSP patch, full248 regression, fresh acceptance, native387/ARM/state/UI integration, MPC CPU result, listening test or audible identity is claimed. Root owns any follow-up model and promotion.
