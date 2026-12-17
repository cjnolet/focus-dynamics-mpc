# Twenty-agent FOCUS / IDX Live experiment results

All20 new independent experiment workers completed in batches of up to3, alongside the coordinator. All use fixed current-main source14090be and the same224 full/4259 named **previously seen development** records. Shared data and independent workers do not constitute fresh validation. No candidate met every frozen target and regression gate; no production DSP/UI/version or device change is promoted here.

| Worker | Experiment | Outcome | Actual coverage |
| --- | --- | --- | --- |
| 1 | [Residual DF1](01-residual-df1/REPORT.md) | Rejected | 2 full +27 named |
| 2 | [True-equality residual clearing](02-true-unity-residual/REPORT.md) | Rejected | 2 full +27 named |
| 3 | [Analytic double sixth root](03-analytic-root/REPORT.md) | Rejected | 2 full +27 named |
| 4 | [Double band gains + analytic root](04-double-bandgain/REPORT.md) | Rejected | 2 full +27 named |
| 5 | [DC-unity SOS normalization](05-dc-unity-sos/REPORT.md) | Preflight rejected | 16416 static; 0 sonic |
| 6 | [Normalized Schur lattice](06-normalized-lattice/REPORT.md) | Rejected | 479/480 static; separate 2 full +27 named |
| 7 | [Bottom/top BW6-squared ablation](07-edge-chain-ablation/REPORT.md) | Both arms rejected | Bottom106 records; top437 necessary records |
| 8 | [True top Butterworth12](08-true-butterworth12/REPORT.md) | Rejected | 5 full +426 named |
| 9 | [Top analysis cutoff at band center](09-top-cutoff-center/REPORT.md) | Rejected | 6 full +447 named |
| 10 | [Endpoint/interior prewarp ablation](10-prewarp-analysis/REPORT.md) | Both arms rejected | Each1 full +105 named |
| 11 | [RMS envelope original/twice tau](11-rms-envelope/REPORT.md) | Both arms rejected | Each1 full +105 named |
| 12 | [Parallel fast/slow maximum envelope](12-dual-envelope/REPORT.md) | Rejected | 2 full +210 named |
| 13 | [Geometric Knee interpolation](13-geometric-knee/REPORT.md) | Rejected | 1 full +39 named |
| 14 | [Cached reference onset audit](14-reference-onset/REPORT.md) | Audit pass | 37 cases; 105 defined paths per output |
| 15 | [Native near-decimal canonicalization](15-native-canonicalization/REPORT.md) | Rejected | 1 full +24 named |
| 16 | [Native Input trim/Bypass metamorphic](16-input-trim-bypass/REPORT.md) | Engineering pass | 180 streams;720 comparisons;12 restores |
| 17 | [Covariance Quick Match](17-quickmatch-covariance/REPORT.md) | Functional target failed | 81 functional;717 scores;224 unused-button streams |
| 18 | [Quick Match interface feasibility](18-quickmatch-interface/REPORT.md) | Bounded mock pass; LIVE unknown | 13 mock cases ×2 builds;22 saved checks |
| 19 | [Perceptual-error descriptors/player](19-perceptual-characterization/REPORT.md) | Descriptive audit | 224 full +4259 named;56817 shortwindows |
| 20 | [One-ULP robustness matrix](20-ulp-robustness/REPORT.md) | Descriptive robustness; old candidate rejected | 120 streams;5490 score rows |

The largest stability candidates repeatedly remove q2 clipping and improve its RMS error by about98%, yet worsen the cold case08 startup witness. The parallel fast/slow envelope gives a particularly strong Soft96 improvement (.0490955→.000121518 ABS), but subsequently fails13 Hard48 windows. The incomplete targets and all failures remain explicit; aggregate gains do not erase them.

Quick Match’s covariance prototype solves all12 quietMix35 cases and24 strong nonzeroMix cases. It retains two48k fullwet noise misses of about0.241dB, reaching22/24 quiettargets. All224 unusedbutton streams (74333834channel samples) remain bitexact. This is promising partial functional evidence, not a qualified complete candidate or a measurement of the actual IDX button algorithm.

The native canonicalization experiment restores nominal values and exact nominal-core waveform parity but adds11 unexpected clipped samples versus the prior actualnative output. Tiny request changes still matter in the core. The separate120-stream ULP matrix confirms substantial sensitivity reductions from history clearing in some cases, plus regressions in10 peak-sensitivity records. The old model’s startup rejection remains unwaived; perturbations are distinct physical requests.

Latency stays separate from dynamics timing: all105 defined cached input-relative signal paths have zero onset delta for both reference andb95; native trim/Bypass also preserves onset and0 API latency. These checks do not identify every internal detector delay or device/host buffer. No audio FIFO or fitted alignment was added. Weighted residual metrics and the private comparator do not establish audibility; no listening/ABX test occurred.

Root independently checked 31721 pins across 14069 unique files and rescored 271 recognizable complete arrays across all224 canonical cases. The latter includes all224 unchanged QuickMatch streams and additive full/named scoring beyond some original early-witness coverage; it does not expand the original experiments’ coverage. One original log seal fails because a final scalar print appended3772bytes after its10673-byte sealed prefix. Root verified that exact prefix and pinned the final append separately; all source/data/result pins match, with0 unexplained failures. The original log-seal failure remains in [the audit](ROOT-FINAL-PIN-AUDIT.json) and [append review](ROOT-APPEND-ONLY-LOG-REVIEW.json).

The archive preserves the lattice’s failed original preflight and separately authorized same-source diagnostic, native signed-zero/projected-dtype reporting corrections, trim’s132→48 vacuous-count correction, and player engineering-test corrections. None changes the frozen sonic equations or gates or relabels an original failure as a pass.

Reference media, dense arrays, libraries, raw state chunks, SDK/vendor code and private player/media/keys remain local. Public source diffs are rejected research artifacts. The main source retains FreqHeads, UIDFQsg,387 ordered IDs,15 controls,4 programs and statev2/8944bytes. [Machine-readable status](RESULTS.json) and [roster](EXPERIMENT-ROSTER.json) preserve the evidence trail.
