# Next twenty FOCUS / IDX Live experiments

All 20 new workers completed their different experiments in parallel batches of up to three, alongside the coordinator. The requested initial merge/push was already complete: clean local and remote main matched `1d4bb919ea1718348757089239276a955eeb93b6`. Its DSP code is unchanged from `14090be`. No additional validated source change was pending.

This batch produced 80 new installed IDX Live mechanism streams, after six exact reproductions of cached references. All other workers used cached references. The canonical baseline of 224 full cases and 4,259 named windows is previously seen development data. New reference grids became research evidence, not fresh candidate acceptance.

| Worker | Idea | Outcome | Actual coverage |
| --- | --- | --- | --- |
| 1 | [Fresh release-response reference grid](01-oracle-release/REPORT.md) | Reference study complete | 56 new streams +5 cached reproductions |
| 2 | [Complex modal shelf states](02-modal-state/REPORT.md) | Rejected | 8 full +511 named +2 prefix aliases |
| 3 | [Smoothed shaped gain](03-gain-ballistics/REPORT.md) | Rejected | 8 full +511 named |
| 4 | [Symmetric Gramian shelf states](04-symmetric-state/REPORT.md) | Preflight and diagnostic rejected | 480 static; separate8 full +511 named |
| 5 | [Instantaneous level to gain ballistics](05-instant-gain/REPORT.md) | Rejected | 8 full +511 named +2 prefix aliases |
| 6 | [Log-amplitude detector envelope](06-log-envelope/REPORT.md) | Rejected | 8 full +511 named |
| 7 | [Diode-style peak detector](07-diode-peak/REPORT.md) | Rejected | 8 full +511 named |
| 8 | [Interior Butterworth12 analysis](08-analysis-bw12/REPORT.md) | Rejected | 8 full +511 named |
| 9 | [Interior Butterworth4 analysis](09-analysis-bw4/REPORT.md) | Rejected | 8 full +511 named |
| 10 | [One-octave detector bandwidth](10-analysis-octave/REPORT.md) | Implemented candidate rejected | Engineering veto; separate8 full +511 named |
| 11 | [Center-frequency prewarping](11-center-prewarp/REPORT.md) | Rejected | 24 full +687 named |
| 12 | [Speed coefficient smoothing](12-speed-smoothing/REPORT.md) | Rejected | 46 full +948 named +2 prefix aliases |
| 13 | [Threshold smoothing in dB](13-threshold-db/REPORT.md) | Rejected | 23 full +682 named +2 prefix aliases |
| 14 | [AutoGain follows smoothed Knee](14-knee-autogain/REPORT.md) | Rejected | 30 full +1260 named |
| 15 | [One-second covariance Quick Match](15-quickmatch-boxcar/REPORT.md) | Original development pass; promotion BLOCKED | 81 periodic cases;224 unused-button streams; separate40 fresh cases |
| 16 | [K-weighted400ms Quick Match](16-quickmatch-kweighted/REPORT.md) | Rejected | 81 cases/243 actions/717 windows;224 unused streams |
| 17 | [Analytic double Priority/Tilt curves](17-exact-curve/REPORT.md) | Target missed; rejected | 24 full +687 named +2 prefix aliases |
| 18 | [Reverse SOS order inside shelves](18-reverse-sos/REPORT.md) | Rejected | 8 full +511 named +2 prefix aliases |
| 19 | [Fresh stereo-link reference discriminator](19-oracle-stereo/REPORT.md) | Reference study complete | 24 new streams +1 cached reproduction |
| 20 | [Reverse whole shelf cascade](20-reverse-cascade/REPORT.md) | Rejected | 8 full +511 named +2 prefix aliases |

No candidate qualified for source promotion. Most audio models improved selected large errors but regressed other fixed windows or clipping counts. Panels were completed as declared even after sonic failures, so their tradeoffs are visible. No failed model was rescued by an average, a different parameter request or a fitted alignment. Prefix aliases are not additional independent failures. Full224 promotion was not earned by these audio models; the Quick Match unused-button paths separately received complete224 bit comparisons.

The new release grid exposes response-shape differences while measured signal onset remains zero. The stereo grid supports cancellation sensitivity consistent with the current MID detector: antiphase SIDE stays near unity while MID and equalpower single channels compress differently. This rules against a simple stereo-energy replacement on those probes; it does not identify all vendor internals. A SIDE impulse cancels exactly from current FOCUS’s MID detector, while its effect on unknown vendor internal paths is not established. No unique release law is inferred. A further cached control contrast moves the SIDE impulse while preserving MID input and the entire pre-event output prefix:48 comparisons show MID differences at most5.59e-9 in reference and3.73e-9 in b95. Internal float arithmetic is unknown, so these tiny differences do not locate a detector path; see [contrast](ROOT-RELEASE-MID-CONTRAST.json).

Root replayed all 16 audio-model candidates on the fixed 56 release inputs in 896 additional streams. This is post-hoc mechanism diagnosis, with every original rejection retained. Center prewarping lowers mean normalized 64 ms RR about1.66% (.00907041→.00892020) but fails its original factorial/startup/clipping criteria. Unchanged paths in the constant-Speed/Manual/neutral-Priority grid do not validate changed Speed, AutoGain or curve behavior. Root h0 strict requires BOTH relativeRMS and peak<=1e-4; oracle01’s separate firsttap absolute-error gate is different. [Replay summary](ROOT-RELEASE-REPLAY-SUMMARY.json) preserves the distinction.

Quick Match was a useful false positive to catch. Its one-second meter passes every original repeating-signal goal, and unused audio is bit exact. Independent review then found a signed-zero full-wet solver bug and an allocation-failure path. Separate corrected v3 engineering fixes pass their arithmetic/fault tests, but the frozen non-repeating study still misses one attainable case after three clicks by +10.9542 dB. Saved powers show a large recent-to-future mismatch; the cause remains unresolved. Baseline failure there does not waive the candidate’s failed goal. A separate feasible static Mix0 state makes v3 change Output from −6 to +24 dB while requested wet authority is zero. This is a static counterexample, not an end-to-end hardware reproduction. No v4 was made or promoted.

Actual 387-parameter native integration of all three Quick Match variants preserves all 224 unused streams (74333834 channel samples per variant), original 81 periodic cases,96 native/core comparisons per variant, 48 cross-version state restores per variant, program names, UID FQsg, FreqHeads and statev2/8944bytes. Native/ARM32/ARM64 builds and resource/fault checks do not override functional failures. The existing wrapper emits no Output/trigger host callbacks in these tests; baseline also lacks them, and notification-pass is explicitly false. CPU figures are desktop measurements; MPC hardware CPU and installation were not tested. [Independent review](quickmatch-independent-review/REVIEW.md), [Mix0 counterexample](quickmatch-zero-authority-review/REVIEW.md) and [native engineering](quickmatch-native-integration/REPORT.md) are authoritative follow-ups to the original periodic benchmark.

Root checked 26484 manifest entries (21549 in authoritative final seals) across 18839 files, with zero authoritative failures, and rescored 691 recognizable complete canonical arrays across all 224 cases. This additive rescore does not enlarge original panel coverage. Two superseded seals retain append discrepancies: a final stdout print and a documented resource paragraph. Both old byte prefixes independently match exactly; corrected final seals pass. See [integrity audit](ROOT-FINAL-PIN-AUDIT.json) and [prefix review](ROOT-SUPERSEDED-SEAL-REVIEW.json). Original preflight/reporting/setup failures remain preserved.

Reference audio, dense arrays, binaries, raw state chunks, SDK code and private input/output media remain local. Reports and rejected source patches are research artifacts. Production DSP, UI, versions, all 387 IDs and installed plugins remain unchanged. No listening/ABX established sonic or audible identity. No audio FIFO or delay fitting was added.

[Machine-readable results](RESULTS.json) · [roster](EXPERIMENT-ROSTER.json) · [primary evidence review](primary-review/REVIEW.md)
