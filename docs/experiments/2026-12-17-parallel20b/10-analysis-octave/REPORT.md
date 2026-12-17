# One-octave interior detector bandwidth

Rejected. The complete fixed panel covers8 full streams and511 original named windows (519 canonical records), plus2 explicitly duplicated stereo-prefix aliases. No full224 run was eligible.

The fixed candidate uses `frequency[b]/sqrt(2)` and `frequency[b]*sqrt(2)` only for interior bands whose original and proposed upper bounds stay below `.499*sampleRate`. Other bounds retain their exact original behavior. The current separately prewarped sixth-order analysis implementation and normalization, detector gain/timing, gain curve, audio shelf geometry, master/Mix path,387-parameter wrapper, versions and FreqHeads remain unchanged. This differs from the earlier linear-prewarp experiment.

| Case | Baseline ABS | Candidate ABS | Canonical material records |
| --- | ---: | ---: | ---: |
| auto-active-soft-manual-r096000 | 0.04909554399 | 0.007792795365 | 0 |
| auto-active-hard-manual-r048000 | 0.0003835721908 | 0.0003835721908 | 0 |
| auto-active-soft-manual-r048000 | 0.0003724423195 | 0.0003724458504 | 10 |
| auto-active-hard-manual-r096000 | 7.95039173e-05 | 7.95039173e-05 | 0 |
| speed-dev-soft-combined-r96000-q2p0 | 0.6674747414 | 0.01434353272 | 2 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.1066382807 | 0.1524803196 | 19 |
| guard-cold-soft-r044100 | 0.00105752559 | 0.001890246171 | 38 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.0006062208492 | 0.01588390179 | 26 |

Four-manual meanABS improves `.012482765604→.002157079331`, exceeding the frozen1e-6 target. q2 improves `.6674747414→.01434353272` and its unexpected clipping count drops101302→0. Soft96 clipping drops1356→25. These improvements do not override4 strict near-unity losses and95 canonical material regressions. Both additional prefix aliases also regress materially; they duplicate original named startup bounds and are not independent failures. There are no per-case unexpected clipping-count increases. Sixteen zero-reference/undefined-RR records remain flagged. All original windows, projections, clips and control bounds are retained.

Engineering checks cover96 filters at8/32/44.1/48/96/192kHz. All17 unqualified endpoint/fallback/disabled filter impulse responses are bit-exact. The24988 analytic/state-space response checks agree within2.104e-13; all24 whole-DSP onset/API-latency checks are zero. However, the widened8kHz band10 fails the frozen unit-peak/edge-magnitude requirement: warped center magnitude`.3667424974` instead of1, lower/upper magnitudes`.1213648021/.5541147724` instead of`.7071067812`. The widened prewarped band produces real transformed poles that the unchanged pole-selection implementation does not realize as the desired unit-peak Butterworth bandpass. This rejects the implemented candidate, not every mathematically correct one-octave design. Explicit real-pair SOS grouping at extreme warp is future work. No exception, normalization fit or pole correction was added.

The original harness stopped at that engineering veto before sonic outputs. Its immutable freeze, engineering record and failed assertion log remain. A separately frozen same-source continuation completed the root-requested8-case diagnostic and retained the rejection. It altered no source, library, qualification, data, target, scoring rule or order. Full224 and its nested193/192,195/194,199/198,224/223 aggregate means remain unevaluated.

Before candidate outputs, all224 full and4259 named baseline scalars recomputed exactly; all8 newly compiled baseline streams matched authoritativeb95 arrays bit for bit. The final saved-output audit exactly reproduces every scored candidate record. `SUMMARY.json` retains all strict/material failures, signed positive deltas and exact alias groups. `source.patch`, source/library manifest, freezes and final pins retain the audit trail.

This uses previously seen cached development data. No reference-plugin loads, new captures, alignment, gain/time/phase fit, production edits, installation, device access or promotion occurred. No audible identity or vendor architecture is established. Dense arrays, reference media, source archives and libraries remain private.
