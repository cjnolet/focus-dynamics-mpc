# Interior true Butterworth12 analysis: rejected

One fixed candidate changes only interior detector bandpasses from the sixth-order transform of a third-order prototype to the twelfth-order transform of a sixth-order Butterworth prototype. Prototype poles are `exp(i*(π/2+π*(2k+1)/12))`, k=0…5. The bandpass transform keeps the original separately prewarped edges, uses six TPT SOS and scales by `width^6/product(natural)`. First/last endpoints, high-frequency fallback and disabled cases retain original BW6 behavior; the active section count excludes unused sections. This differs from the earlier endpoint-only BW6-squared and topBW12 trials. No fitted cutoff, tau, initialization, gain, alignment or alternate candidate.

**Rejected after the complete prescribed eight-case panel: 8 full streams +511 original named windows =519 records.** All eight were completed despite sonic failures, as frozen. Four baseline strict records are lost, 48 full/named records fail material gates, and case08 unexpected clipped channel samples increase **1,273 →4,359** at both `.989999` and legacy `.99` (reference magnitude below `.9`). The count increases by3,086; there are3,476 newly clipped locations. These are distinct quantities.

The four-Manual primary target passes: mean full-stream ABS RMS `0.0124827656039 →0.00441908707402`, decrease `0.00806367852985`, exceeding the required `1e-6`. The q2 outlier also improves substantially and has no unexpected clipped samples. These gains do not override the failed gates.

| Full stream | ABS RMS baseline → candidate | RR baseline → candidate | Peak baseline → candidate | Material records |
| --- | --- | --- | --- | ---: |
| auto-active-soft-manual-r096000 | 0.0490955439878 → 0.0168408310949 | 3.59303131195 → 1.23248727946 | 1.00278172269 → 0.996911221649 | 4 |
| auto-active-hard-manual-r048000 | 0.000383572190841 → 0.000383572190841 | 0.0273262932327 → 0.0273262932327 | 0.0324135124683 → 0.0324135124683 | 0 |
| auto-active-soft-manual-r048000 | 0.000372442319494 → 0.000372441093067 | 0.0271362617287 → 0.0271361723709 | 0.0297431200743 → 0.029743231833 | 0 |
| auto-active-hard-manual-r096000 | 7.95039173033e-05 → 7.95039173033e-05 | 0.00568813399888 → 0.00568813399888 | 0.00831279158592 → 0.00831279158592 | 0 |
| speed-dev-soft-combined-r96000-q2p0 | 0.667474741408 → 0.00876957030955 | 12.1433354926 → 0.159544365933 | 1.33259925246 → 0.0933491587639 | 0 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.106638280741 → 0.139626018309 | 0.157130107551 → 0.205737106051 | 1.98000001907 → 1.98000001907 | 16 |
| guard-cold-soft-r044100 | 0.00105752559031 → 0.00105672989678 | 0.0182441136444 → 0.0182303865787 | 0.00347159337252 → 0.00328756589442 | 2 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.000606220849173 → 0.00638732492464 | 0.00647978919981 → 0.0682730049929 | 0.00764524191618 → 0.0116259679198 | 26 |

All four strict losses are correlated original near-unity Priority windows beginning at frame33,487: segment, post5ms, post20ms and post200ms. Their baseline RR is about `3.23e-6` with peak `4.32e-7`; candidate RR is `0.0546…0.0573` with peak `0.0093594`. All26 records on that stream fail the material gate. Material failures also include four Soft96 Manual records, sixteen case08 records and two coldSoft44.1 startup records. `SUMMARY.json` preserves every strict/material failed scalar record and original bounds; no aliased windows were pooled or omitted.

Case08 first480 improves (stereo RR `0.0368002 →0.0173463`, peak `0.273612 →0.121920`) while the complete stream regresses and clips more. ColdSoft44.1 first882 stereo RR rises `0.00908462 →0.01028843` and peak `0.00212879 →0.00247124`; stereo and MID are the two material failures. These full and startup results were all scored using the original saved bounds.

The panel retains 131 positive-delta records and 16 zero-reference/undefined-RR records. Raw128 calls shorten only at original control boundaries, fresh core per stream, original controls/data and all original samples retained. No waveform normalization, trimming or gain/time/phase fit. All224 saved current-main arrays reproduced all4,483 scalar records exactly before any candidate output, using only the normative current-main prediction manifest.

Engineering passes: 118 interior impulse/analytic-response comparisons at nine rates have maximum absolute complex error `5.61373005084e-12` against the frozen `1e-8` bound. The analytic response has unit peak and unchanged −3.0103dB edges within floating roundoff. All26 endpoint/fallback/disabled impulse comparisons are bit exact. All21 bypass/neutral/active whole-core impulse checks at seven rates have onset frame0 and reported latency0. Detector phase/ringing is separate from signal onset; no audio FIFO or fixed delay was added.

Only the private archived `include/focus/live_analysis.hpp` changes from exact main `1d4bb919ea1718348757089239276a955eeb93b6`. Audio shelf/root/envelope/gain/control, MPC387 IDs/order, fifteen persistent controls, four programs, FreqHeads, UID FQsg, statev2/8944 and version source remain unchanged. Frozen source/library/helper/data pins were reverified unchanged.

Full224 and original nested193/192,195/194,199/198,224/223 mean gates are **not evaluated**, because the necessary panel failed. This is seen development evidence only. No new reference-plugin load/capture, production change, deployment, hardware action, external publication or fresh/native/ARM/sanitizer acceptance. No sonic or audible identity is established.

Candidate analysis SHA-256: `59f87f7b724efb1e1c56674da2d0b8b21618d0e403e7b272fe93291eff0a5296`.
Candidate library SHA-256: `25fb28daff1fbc6bb27cd9d86bb998b31cceb9c4b7e08d27104726ef25ff1f8b`.
Experiment freeze SHA-256: `036824c0e44f291ebfcef4991687f0a9f5c530dadd6c6a38bbf5fd279f81f429`.

`candidate.patch`, `SOURCE-MANIFEST.json`, `SUMMARY.json` and this report form the scalar/source handoff. `RUN.json` retains all519 scored records. `ENGINEERING.json` retains response/onset checks. `FINAL-PINS.json` seals outputs only after the execution writer has closed. Dense arrays, binaries, raw/reference media and private absolute-path manifests remain local.
