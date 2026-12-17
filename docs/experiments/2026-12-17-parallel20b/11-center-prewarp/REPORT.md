# Interior center-frequency prewarp

Rejected after the entire fixed24-stream necessary panel:16 Priority/Tilt factorial cases plus8 common witnesses, with all687 original named windows (711 full/named records). The target factorial mean ABS error increases from .023378991726110635 to .023379021793191016, a3.006708e-8 increase rather than the required decrease of at least1e-7. Full224 and its nested193/192,195/194,199/198,224/223 mean gates were not run, as frozen.

The candidate preserves all87 baseline strict named passes (no strict full passes in this panel), but fails27 material named records:8 in case08,10 in coldSoft44.1,7 in Soft96manual, and2 in the near-unity Priority witness. Unexpected clipping channel counts increase in q2 from101302 to101303 and case08 from1273 to1601; legacy .99 counts match those values. No failures were discarded.

| Witness | Full ABS baseline → candidate | Material named records | Unexpected clipping baseline → candidate |
| --- | --- | --- | --- |
| case08 strong limiting96k | .106638281 → .111566980 | 8 | 1273 → 1601 |
| coldSoft44.1k | .001057526 → .000750379 | 10 | 0 → 0 |
| Soft96manual | .049095544 → .035022241 | 7 | 1356 → 684 |
| Near-unity Priority48k | .000606221 → .000499385 | 2 | 0 → 0 |

Full-stream improvements do not override original window regressions. ColdSoft44.1's stereo first882 RR rises .00908461645 → .01186246086; its corresponding MID record also fails. Case08's two original first480 stereo aliases pass material gates (both are retained); its8 failures occur later. Soft96manual's two normalized-SIDE release aliases over [264000,288000] both fail, RR .294363598 →4.375218498 and projected peak9.979064226 →64.173467934. These projected values are not raw output peaks. All original aliases, projections, overlapping windows and zero-reference flags remain intact;711 records are correlated development evidence.

Only `include/focus/live_analysis.hpp` changes in a private archive of exact main1d4bb919. For an interior band's original physical edges L/U, f0=sqrt(L*U), g0=tan(pi*f0/sr), relativeWidth=(U-L)/f0, center2=g0² and width=g0*relativeWidth. The original third-order Butterworth to sixth-order bandpass transform and unitpeak normalization follow unchanged. First/last/highfallback and disabled paths, detector/envelope, shelves, roots, gain/curve/master/Mix and audio routing remain unchanged. This differs from prior separate-edge analog and baseline separate-edge tan laws; the older fullanalog failure assertion still lacks a corroborating result artifact.

Engineering passes:96 filter configurations,24751 independent polynomial/state-space analytic response comparisons with maximum complex absolute error1.78937e-13 (frozen1e-8 bound), center unit-magnitude maximum error2.12497e-13, and17 unaffected filter impulses bit-exact to the rebuilt baseline for8192 samples each. Relative roundoff with1e-12 denominator floor is3.09067e-12. All8 whole-DSP neutral/active impulse onset and reported latency checks are zero; no audio delay or FIFO was added. Before candidate execution, all224 full/4259 named baseline scalars recomputed exactly, and all24 source-baseline complete streams matched authoritative cachedb95 arrays bit for bit.

The source manifest confirms every other archived file unchanged, preserving the387-parameter MPC/UI source and state contract. This lane does not add wrapper, sanitizer or device validation. Original full input arrays, physical requests, event bounds and raw128 calls were retained, with no alignment or gain/time/phase fit. All sources, libraries, dependencies, outputs and the closed run log are pinned. No reference-plugin load/capture, production edit, install, restart or promotion occurred. These are seen development data; no audible identity or vendor architecture is established.

`SUMMARY.json` lists every material failure, exact requested early windows, aliases and scalar outcomes. `RUN.json`, `EXPERIMENT-FREEZE.json`, `SOURCE-MANIFEST.json`, the patch and `OUTPUT-PINS.json` retain the local audit. Reference media, dense arrays, binaries, SDK/vendor code and private paths remain outside the public report package.
