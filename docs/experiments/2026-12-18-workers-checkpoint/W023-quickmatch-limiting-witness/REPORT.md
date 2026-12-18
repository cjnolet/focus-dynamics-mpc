# W023: Quick Match under reachable strong clipping

**REJECT_STRONG_CLIPPING_FUNCTIONAL_HYPOTHESIS.** Exact W008 fails the prospectively frozen strong-clipping necessary condition. All eight stationary procedural cases are independently endpoint-bracketed, yet none reaches the ±0.1 dB future RMS target after the first, second, or third click. This is a complete functional counterexample panel, not a new source candidate or an IDX-button identity measurement. No repair, fallback, sweep, case replacement, or level adjustment followed the results.

PLAN-FREEZE.json SHA256 `f72e330775b9611ecabffc4f4485acf7dd3d5f4da9b21bdfe9359605047f4089` pins all equations, seeds, case order, controls, source/library identities, FP shim, and gates before any audio processing. The exact W008 library is `3849df6b7b807278db145a82aeaa1c86113722fb14c62a5c73c067ec271dae10`; the original accepted E056 ratio library is `1f101a558764797a774369659a207dcb397cb55b62b14a2077e9dd932407f10a`. W008's existing quiet-stationary result remains unchanged; this test rejects extending that result to reachable strong clipping.

The eight cases cross 48/96 kHz, Mix 35/100, and two new seeded stationary signal classes: colored Gaussian and sparse bursts plus noise. Threshold −12 dB/Hard/manual and −18 dB/Soft/Auto are balanced across each factor; Speed is 8.6, Priority is off, Tilt is zero, and initial Output is +18 dB. Fixed equations use PCG64, a colored Gaussian AR(1) with coefficient .72 and scale .56, or independent .25 Gaussian noise plus 1.7 times a .90 AR(1) driven by .015-probability Gaussian impulses. A two-second generator lead-in is discarded before producing the eleven-second input; it is never fed to the plugin. There is no amplitude normalization. Actual pooled input RMS is .532870–.561565, absolute peaks are 2.68957–7.91297, and all level/crest gates pass. Warm-window clipping before any click is 32.9792%–82.4667% of channel samples, exceeding the frozen 1% strong-clipping gate for every case and model.

All sixteen constant-Output E056 endpoint renders completed before either model's click replay. First and third future-window errors at Output −30 are −31.6725 to −3.65944 dB; at Output +24 they are +3.71437 to +4.97747 dB. Thus all eight cases pass the fixed endpoint reachability test, with no fitted gain or root search. FEASIBILITY.json SHA256 `00a6c24ce8b634fc70c9450e19bc6f14d76be2abb6e417528a8c3a2eb9429589` is the sealed endpoint authority. Endpoint bracketing is a sufficient continuity test per window; no unbracketed cases occurred. It does not claim one fitted Output would exactly null all windows.

Clicks occur at 5/7/9 seconds. Pooled stereo RMS is measured in [6,7), [8,9), and [10,11) seconds, retaining every clipped sample. The signed error is output minus input in dB.

| Case | E056 first | W008 first | E056 third | W008 third |
| --- | ---: | ---: | ---: | ---: |
| 48k / Mix35 / Gaussian | +3.021247 | −0.619081 | +1.781167 | −0.635802 |
| 48k / Mix35 / bursts + noise | +1.689452 | −2.765909 | +0.624228 | −2.859129 |
| 48k / Mix100 / Gaussian | +3.859409 | −0.567957 | +2.112449 | −0.640208 |
| 48k / Mix100 / bursts + noise | +3.672351 | −2.744388 | +1.554314 | −2.723686 |
| 96k / Mix35 / Gaussian | +2.664470 | −0.617891 | +1.550789 | −0.596852 |
| 96k / Mix35 / bursts + noise | +1.886919 | −2.812055 | +0.941271 | −2.733650 |
| 96k / Mix100 / Gaussian | +3.971778 | −0.618300 | +2.512339 | −0.613964 |
| 96k / Mix100 / bursts + noise | +3.322517 | −2.647938 | +1.107010 | −2.947704 |

| Metric across eight cases | E056 | W008 |
| --- | ---: | ---: |
| First-click mean absolute error, dB | 3.011017844 | 1.674189912 |
| Second-click mean absolute error, dB | 2.266221692 | 1.688771321 |
| Third-click mean absolute error, dB | 1.522945872 | 1.718874232 |
| First / second / third ±0.1 dB passes | 0 / 0 / 0 | 0 / 0 / 0 |
| First-window clipped channel samples | 534257 | 77835 |
| Second-window clipped channel samples | 396805 | 78407 |
| Third-window clipped channel samples | 289848 | 78001 |

Clipping counts use `absY >= .989999`; legacy `.99` counts are retained separately in every scalar case record. Only E056's third total differs at that threshold: 289846. Every warm, future, and full-stream count and peak is retained in endpoint-cases and functional-cases. W008 has no increased future clipping count versus E056 in any of the twenty-four comparisons. Reduced clipping and the improved first-click mean do not satisfy the failed RMS gate; the third-click mean error is worse. No E056 ±0.1 dB pass is lost because E056 had none on this panel.

All other frozen gates pass: complete eight-case coverage, finite legal controls/audio, only Output mutations, exact paired pre-click audio hashes, API latency zero, deterministic regenerated input hashes, and restoration of the caller FP environment around every exact CAPI process/click. The standalone ARM64 shim enables FPCR.FZ to match native denormal handling without changing model source or library bytes. Thirty-two fresh-core streams ran with raw 128-frame calls, no resets/priming, no resampling, no fitted timing/phase, and no audio FIFO. Actual native/ARM/state/UI tests were not repeated here; W017's existing parity evidence was read as instructed.

The source solver uses pre-clip wet/dry power and covariance, while the measured output includes the final hard clip. These failures expose the strong-clipping scope limit of that quadratic method. They do not identify IDX's button algorithm, prove that every fraction of the error comes from clipping alone, or authorize a revised algorithm.

Sixteen temporary case inputs were generated casewise, hash-verified on regeneration, and removed with their owned TemporaryDirectory contexts. No audio arrays, telemetry vectors, or full corpus remain in this lane. A separate post-run scalar/pin audit passes 291 checks, including independent RMS/aggregate recalculation, all endpoint controls constant, clip-count bounds, source/library pins, and absence of owned temporary audio. The initial standalone-shim compile omitted explicit SDK/libc++ flags; SETUP-PREFLIGHT.json preserves that pre-freeze setup failure and its successful flag correction. No scientific equations, gates, or frozen script changed after the freeze.

No W020 results were read, no reference/Waves loads or captures occurred, and no production source, Git, hardware, global plugin, or device was changed. There is no fresh oracle, listening/audible identity, hardware CPU, or deployment acceptance claim. No candidate patch is applicable; this lane retains the unchanged source pins, scalar outcomes, endpoint authority, reproducible harness, report, and final pins only.
