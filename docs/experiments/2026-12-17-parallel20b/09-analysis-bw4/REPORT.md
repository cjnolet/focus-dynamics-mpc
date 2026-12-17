# Fourth-order interior analysis: rejected

The fixed BW4 interior candidate fails the necessary development panel. All **8 full streams +511 original named windows (519 records)** completed despite sonic failures. Full224 was not run because the panel did not qualify. Every sample, original control boundary, projection and overlapping/aliased window was retained. These are previously seen development data; there is no fresh or audible-identity claim.

Only `include/focus/live_analysis.hpp` changes from exact main `1d4bb919ea1718348757089239276a955eeb93b6`: the interior BP is the fourth-order transform of the fixed second-order Butterworth prototype, using the same separately prewarped edges and scale `width^2/product(natural)`. First/last/high-fallback BW6 paths retain three SOS. Audio shelves, root, detector envelope, gain/master/Mix and the387-parameter MPC/UI contract remain unchanged. See [patch](candidate.patch) and [source manifest](SOURCE-MANIFEST.json).

The four designated Manual streams meet the assigned mean-ABS target: **0.012482765604 →0.010272780157**, a decrease of0.002209985447 (required≥0.000001). That does not override **86 material RR/peak regression records** and **one full-case unexpected-clipping count increase**. There are0 lost baseline strict passes; strict records rise60→67. All217 records with any positive ABS/RR/peak delta remain in [RUN.json](RUN.json).

| Fixed panel order | Full ABS, baseline→candidate | Material records | Unexpected clips≥.989999, ref<.9 |
| --- | --- | --- | --- |
| auto-active-soft-manual-r096000 | 0.04909554399 →0.04025231545 | 14 | 1356 →892 |
| auto-active-hard-manual-r048000 | 0.0003835721908 →0.0003835721908 | 0 | 0 →0 |
| auto-active-soft-manual-r048000 | 0.0003724423195 →0.0003757290653 | 14 | 0 →0 |
| auto-active-hard-manual-r096000 | 7.95039173e-05 →7.95039173e-05 | 0 | 0 →0 |
| speed-dev-soft-combined-r96000-q2p0 | 0.6674747414 →0.0130778892 | 2 | 101302 →0 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.1066382807 →0.1579813629 | 20 | 1273 →2677 |
| guard-cold-soft-r044100 | 0.00105752559 →0.001137185457 | 32 | 0 →0 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.0006062208492 →0.0006285473823 | 4 | 0 →0 |

The case08 first480-sample record worsens RR0.0368002001→0.0483582303 and peak0.273612358→0.332147762. Its two original names score the same stereo bounds and are both retained. Full case08 unexpected clipping rises1,273→2,677 (net+1,404);1,932 new channel locations are descriptive, not the count gate. The guard44 first882 normalized-Side projection worsens RR0.00901418162→0.0117709991 and peak0.00978499651→0.0123112202; its two original aliases also remain. All nested and overlapping windows are correlated. The two Hard Manual outputs are bit-exact to baseline.

Engineering passes:118 altered-interior impulse responses agree with the fixed analytic bilinear BW4 transfer within4.41958e-13 maximum complex error (frozen limit1e-8); all26 untouched endpoint/fallback/disabled impulses are uint64 bit-exact. All21 whole-core bypass/neutral/active impulse paths have signal onset0 and reported latency0. Stable digital poles, unit-peak and−3.0103dB edge responses pass. Detector phase/settling is separate from audio latency; no audio FIFO was added. [Engineering scalars](ENGINEERING.json).

All224 baseline saved full/named metrics reproduced exactly before candidate output. A separate direct scorer then reproduced all1,038 baseline/candidate panel record metrics exactly;16 zero-reference/undefined-RR records per variant and17 alias groups remain explicit. [Scalar cross-check](SCALAR-CROSSCHECK.json).

No full224 scope-mean claim is made. No oracle/plugin loads, production checkout edits, device action, deployment or source promotion occurred. Frozen source/library/data/order/gates pins were verified unchanged after the panel; final logs are sealed only after the experiment writer exited. [Summary](SUMMARY.json), [freeze](EXPERIMENT-FREEZE.json), final pins (`FINAL-PINS.json`; private or omitted artifact).
