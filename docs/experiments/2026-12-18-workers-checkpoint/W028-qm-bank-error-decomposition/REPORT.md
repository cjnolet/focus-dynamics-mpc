# W028: Quick Match bank interpolation and future-window error

The fixed W026 bank is adequate for its **past 300 ms EMA objective on all 24 tested commands**. Every fresh, constant-selected-Output counterfactual replay is within 0.1 dB of its actual input EMA. The largest mismatch is **0.018936637 dB**. The five original future-window misses remain, including the four original first/third failures in two 96 kHz sparse-burst programs. W026 remains rejected; this diagnostic does not promote its model or relax its future-window requirement.

This constrains the next research target: a denser grid or more precise interpolation cannot by itself account for the approximately 0.15–0.30 dB future errors in these programs. Those commands already match the same past input to 0.00144–0.00706 dB. Later signal statistics, meter weighting and output response need separate treatment if the future-window objective is retained. No future guarantee follows from matching a past EMA, and this experiment does not establish the installed IDX button algorithm.

## Frozen method

PLAN-FREEZE.json SHA256 `5d00be0253929031e44d7b67a70955be67308aafd00527bbea02b8cdcfa53c32` was written before any W028 synthetic/audio processing. It pins the exact W026 library (`87f5f9f46d7f645fc8afcc784f255cfa289b393c403fad4f53b5dbbedb06580e`), eight unchanged headers, original eight case definitions/input hashes, all three original float32 Output commands per case, original bank powers, original future outcomes, runner, observer and equations. No model/grid/interpolation/control change, scan, fit or bisection occurred.

For each original 5/7/9-second click, a fresh core processes the **same input past prefix**, with that click's selected Output constant from frame 0. All other original controls remain fixed, including Auto Gain, Threshold and Mix. The existing gain state starts at 1 and follows the unchanged 20 ms smoother. No Quick Match call, priming, extra reset, gain rescaling, alignment, clipped-sample omission, resampling or audio FIFO is used. These constant-Output histories match W026's virtual-node semantics.

Processing uses the exact existing W026 `focus_core_new/process/free` C API, raw 128-frame blocks shortened only at original 5/7/9-second boundaries, stopping immediately before the selected click. An independent lane-local meter computes stereo input/output powers from actual raw float32 samples, in binary64, using `P += alpha*(samplePower-P)` and `alpha=1-exp(-1/(rate*0.300))`. The reported recent error is `E=10log10(Pout/Pin)`.

A separate read-only observer includes the exact unchanged W026 headers and exposes existing unrounded core powers. It changes neither the audio processor nor the library. Every counterfactual output sample is also compared as uint32 against a separate fresh replay through W026's original review API: **24,192,000/24,192,000 compared channel samples match exactly**. All input EMAs equal core inputPower exactly; maximum rawfloat versus unrounded output-power difference is 2.769394436e-9 (maximum dB difference 3.967062981e-8). Both definitions pass the 0.1 dB objective. Every FP scope restores its prior state and every measured API latency is zero.

## Results

Errors below are output minus input, in dB. Triples correspond to the first, second and third commands.

| Case | Exact past EMA errors | Original future one-second errors |
| --- | --- | --- |
| 48 kHz / Mix 35 / colored Gaussian | +0.00217, +0.00177, +0.00155 | +0.01607, +0.01359, −0.03548 |
| 48 kHz / Mix 35 / sparse bursts | +0.00070, +0.00096, +0.00185 | −0.00400, −0.07032, +0.00718 |
| 48 kHz / Mix 100 / colored Gaussian | +0.01894, +0.01475, +0.01567 | +0.08715, −0.00422, −0.00676 |
| 48 kHz / Mix 100 / sparse bursts | +0.00670, +0.00630, +0.00591 | +0.04081, +0.03771, +0.00006 |
| 96 kHz / Mix 35 / colored Gaussian | +0.00302, +0.00306, +0.00348 | −0.00703, +0.00918, +0.03467 |
| 96 kHz / Mix 35 / sparse bursts | +0.00144, +0.00183, +0.00186 | **−0.15290**, −0.06453, **+0.21423** |
| 96 kHz / Mix 100 / colored Gaussian | +0.01680, +0.01782, +0.01757 | −0.01015, +0.01103, +0.01617 |
| 96 kHz / Mix 100 / sparse bursts | +0.00531, +0.00706, +0.00628 | **+0.30146**, **+0.16494**, **−0.21727** |

Recent-EMA passes are 8/8 at each command, versus the unchanged future passes of 6/8, 7/8 and 6/8. The first/second/third recent maximum absolute errors are 0.018936637 / 0.017823127 / 0.017574489 dB. Reconstructing bank prediction at the actual float32 command gives at most 1.217730615e-7 dB from its target. Thus the approximately 0.00070–0.01894 dB recent errors measure interpolation/continuous-command mismatch rather than a command-reconstruction error.

The future residual has the exact power identity

`F-E = 10log10(Pout_future/Pout_recentEMA) - 10log10(Pin_future/Pin_recentEMA)`.

The reporting-only scalar audit reconstructs this identity from the frozen sums and powers; maximum identity error is 1.332267630e-15 dB. All five original future misses show:

| 96 kHz sparse case / command | Recent E | Future F | F−E | Input power shift | Output power shift |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mix 35 / 1 | +0.00144 | −0.15290 | −0.15434 | +0.25338 | +0.09904 |
| Mix 35 / 3 | +0.00186 | +0.21423 | +0.21238 | −0.26388 | −0.05150 |
| Mix 100 / 1 | +0.00531 | +0.30146 | +0.29615 | −0.29470 | +0.00145 |
| Mix 100 / 2 | +0.00706 | +0.16494 | +0.15788 | −0.20052 | −0.04264 |
| Mix 100 / 3 | +0.00628 | −0.21727 | −0.22355 | +0.17707 | −0.04648 |

These are different time weightings and later signal intervals, not reference alignment or fitted gain. The residual also retains any original command-history difference; it is not an assertion that input power alone causes every discrepancy. No future audio was rerendered: original audited W026 future outputs were reused, their RMS errors independently reconstructed from saved sums, and their input powers verified against the regenerated exact input.

## Clipping and input variation

All clipped samples remain included. Each counterfactual prefix records exact threshold counts, cumulative clipped-output energy, EMA clipped energy and clip fraction, plus the legacy .99 count. Each command also records recent-EMA, preceding-one-second and future-one-second input RMS, burst fraction (`abs(input)>=1`), burst energy share, crest and frame-power variation. FUTURE-RECENT-SPLIT.json contains all 24 scalar decompositions.

For the five future misses, recent output clip fractions range 11.33–14.60%; future fractions range 11.85–14.52%. Their clipped-sample shares of output energy are about 41.72–47.19% recently and 42.62–46.92% in future windows. In every original future window the .989999 and .99 counts agree and the peak equals float32(.99), so future clipped-output energy can be recovered exactly from those scalar counts and the float32 ceiling. This is output energy at clipping, not an estimate of unobserved preclip lost energy.

The burst statistics change alongside the input-power shifts. For example, Mix100/first input above-unity fraction falls from 6.230% (recent EMA) to 5.661% (future), its share of input energy falls from 68.617% to 66.740%, and input power drops 0.29470 dB. Its heavily clipped output power moves only +0.00145 dB, leaving a +0.29615 dB future-minus-recent residual. Mix35/third has the reverse direction: input power falls 0.26388 dB while output falls only 0.05150 dB, leaving +0.21238 dB. These observed differences support the time-window constraint without identifying a unique replacement estimator.

## Verification and limits

The known synthetic fixture contains five stereo [2,−2] frames followed by seven [.5,−.5] frames, clipped to float32 ±.99. Its independently known ten clipped channel samples and energy agree; separate `math.fsum` closed-form exponential weighting and direct Python recurrence agree with the raw meter to at most 2.168404345e-19 power units.

The final independent standard-library audit passes **913 scalar/source/pin checks**, imports no frozen runner/DSP helper and processes no audio. Its first version failed an additional reporting check because a fixed 1e-7 cumulative clipped-energy tolerance ignored binary64 summation over up to 864000 frames. The original audit, plan and failure log are preserved. SCALAR-AUDIT-SETUP-CORRECTION.json and the additive v2 audit use the standard count-scaled `gamma_N` summation bound. The scientific runner, original results and recent-EMA gates were unchanged; no audio was rerendered for this correction.

All eight owned temporary input directories were removed casewise. No candidate output audio/dense telemetry is retained. Source/library pins remain unchanged. This lane changed no W026 files, production source, Git/index, UI, device or installed plugin, and made no Waves/reference call. Its outcome is a completed functional diagnostic, not development eligibility, waveform acceptance, fresh acceptance, hardware CPU validation, listening identity or a vendor-internal algorithm claim.
