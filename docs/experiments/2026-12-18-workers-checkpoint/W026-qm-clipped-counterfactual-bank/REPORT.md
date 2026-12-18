# W026: fixed clipped counterfactual Quick Match bank

**REJECT_FIXED_COUNTERFACTUAL_BANK.** One prospectively frozen model completed all48 initial programs. It improves the8 reachable strong-clipping cases substantially, but two96kHz burst programs fail the unchanged first/third±0.1dB requirement. No retuning, alternate grid, interpolation change, extra fallback, case replacement or conditional extension followed. Development eligibility and true acceptance are both false.

PLAN-FREEZE.json SHA256`ebf5efa7853cb2c7fa7e56fa5ecb8025d3fe9889ba7928c51634f785f3e86127` pins exact equations, source, libraries,48 inputs/procedural definitions, original controls/windows, independent endpoint authority, engineering and conditional gates before any processing. Current-source24b2344/E056 and W008 remain immutable.

The candidate retains W008's exact quadratic,300ms dry/wet/cross moments, signbit root and guards. It adds33 counterfactual manual Output nodes G_j=−30+54j/32dB. Each virtual gain resets to1 and follows the existing20ms smoother toward the existing amplitudeFromDb(float(G_j)+currentfloatmakeup); targets are cached on makeup change. Every sample uses the current wet signal and actual smoothed blend, applies the existing±.99 clip, and updates300ms stereo power and nonnegative preclip-minus-postclip power-loss EMAs. Actual audio arithmetic is unchanged.

At a click, if the two grid nodes beside W008's clamped analytic manualdB both have clipping loss≤1e−6×max(inputPower,1e−30), the analytic result is retained exactly. Otherwise the candidate selects the first ascending adjacent pair bracketing input power, interpolates **linear manual gain** between10^(G_j/20), and converts to legal Output dB. With no bracket it selects the legal endpoint having smaller power error, ties lower. All144 functional clicks independently reproduce this rule:120 analytic branches and24 clipped-power brackets; no endpoint fallback occurred. The endpoint fallback therefore has source review but no exercised functional case in this panel.

This differs from prior parallel20c/18's one-second dry/wet sample ring and48 bisection scans. W026 retains no audio history, uses fixed storage, and performs no signal/rate selection or parameter sweep. Prior18's failure remains intact and is not relabelled as this experiment.

All8 strong cases reuse W023's pinned endpoint reachability authority and exact procedural inputs. All32 quiet stationary plus8 changing-signal/control diagnostics reuse W008's pinned inputs, endpoint authority and E056/W008 scalar baselines. Fresh candidate cores process raw128 blocks shortened only at the original event bounds. Clicks are5/7/9s; pooled stereo RMS is measured in[6,7),[8,9),[10,11)s with every clipped sample retained. No alignment, gain fit, resampling, extra reset/priming, audio FIFO or intentional latency is added.

| Strong8 metric | E056 | W008 | W026 |
| --- | ---: | ---: | ---: |
| First-click±0.1dB passes |0/8|0/8|6/8|
| Second-click±0.1dB passes |0/8|0/8|7/8|
| Third-click±0.1dB passes |0/8|0/8|6/8|
| First mean absolute error,dB |3.011017844|1.674189912|0.077447050|
| Third mean absolute error,dB |1.522945872|1.718874232|0.066478343|
| First-window clipped channel samples |534257|77835|139273|
| Second-window clipped channel samples |396805|78407|139377|
| Third-window clipped channel samples |289848|78001|139303|

| Failing stationary program | First error,dB | Third error,dB |
| --- | ---: | ---: |
|96kHz/Mix35/sparse bursts+noise|−0.152900718|+0.214233981|
|96kHz/Mix100/sparse bursts+noise|+0.301460101|−0.217271964|

These four failed checks are two programs. Both remain independently endpoint-bracketed. Improved means cannot waive the failures. Every strong future window clips more than W008 and less than E056; clipping is explicitly reported rather than omitted or made an undeclared success criterion. Full-stream, warm-window and all future-window counts retain both .989999 and legacy .99 conventions in scalar case records. This experiment does not determine whether remaining future errors chiefly arise from interpolation, recent-power statistics, or later content/dynamics.

All40 quieter/diagnostic complete candidate outputs are raw-bit-exact to W008. Consequently the32 quiet stationary cases retain all first/third passes and have zero degradation; the8 diagnostics retain the original two first-click Threshold-step misses and later passes. All48 paired pre-click hashes equal E056/W008. Every click changes only Output, all controls/audio remain finite and legal, and every measured API latency is0. Only the all-bracketed stationary target gate fails. The conditional248-unused-button and W02032 runs were correctly skipped; no full inventory or new independent panel pass is claimed.

Engineering passes normally and under ASan+UBSan. Each build covers675 original Decimal analytic fixtures(maximum error2.497704543e−10dB),7 unchanged guards,6 rate/partition comparisons(44.1/48/96kHz;37/1 versus128), covariance PSD checks, reset bank/moment checks, and zero process/click/reset operator-new allocations. An independently compiled W008 preclip observer owns33 fresh constant-Output cores; its only observer change removes final clipping, and the harness independently clips its float output and computes EMA power/loss. Across6204 node/checkpoint comparisons per build, including threshold/AutoGain/Knee/Mix changes, maximum clipped-power disagreement is1.427260254e−10 and maximum loss error divided by(1+loss) is1.763899497e−9. Both are below the prospectively frozen bounds. The observer is an engineering oracle, not a second candidate. ASan leak detection is disabled because unsupported in this environment.

The bank uses four33-double arrays: **1056bytes**, plus a cached float/padding; the complete candidate object is246208bytes. A frozen5-trial Mac microbenchmark of24000frames/trial at48kHz measures unsanitized E056 median582.328ns/frame(range578.323–585.158) and candidate712.825ns/frame(range703.689–717.795): **1.2241×**, about22.4% more time. Trials include the same procedural input generation and128-frame calls; they are a local relative cost diagnostic, not a pure DSP-cycle or hardware CPU guarantee. Sanitized timings are retained separately and not used as a production estimate. MPC CPU, preview-call cost, native387/ARM/state/UI integration, host ownership and hardware roundtrip were not tested here.

An additive independent standard-library audit passes874 scalar/source/pin checks. It independently reconstructs all144 button branch/command choices, all192 candidate RMS windows, clipping bounds, panel summaries, exact40-output and48-preclick hashes, source scope, and conditional-run suppression. It imports no frozen result reducer and processes no audio. Maximum independent RMS reduction difference is0dB. Seven of the eight headers are identical to E056/W008; only the declared dynamics header differs. No wrapper/UI/runtime identity field was edited.

Only one transient strong input file exists at a time and all8 owned temporary directories are removed. Known inputs are read-only memmaps. No candidate output array, dense telemetry/audio corpus, Waves/reference load, Git action, production edit, device/install/restart or global plugin change occurred. No installed IDX-button identity, fresh-reference acceptance, listening/audible identity or deployment claim follows. RESULT.json, INDEPENDENT-SCALAR-AUDIT.json, candidate.patch, bank-only.patch and FINAL-PINS.json retain the sealed evidence.
