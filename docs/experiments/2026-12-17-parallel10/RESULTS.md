# Ten-agent FOCUS / IDX Live experiment results

All ten workers completed, in parallel batches of up to three. Remote `main` is already merged and pushed at `14090be` ([PR #3](https://github.com/cjnolet/focus-dynamics-mpc/pull/3)). No experimental DSP change qualified for promotion.

Every sonic lane used the unchanged current-main baseline:224 streams and 4,259 named windows. All are seen development evidence. Independent workers do not constitute independent fresh validation. No new IDX captures or hardware installations occurred in this batch.

| Agent | Experiment | Result | Coverage |
| --- | --- | --- | --- |
| 1 | [Unity history clearing](01-history-clear/REPORT.md) | Rejected | 2 streams; fixed startup witness failed |
| 2 | [Previous detector energy](02-energy-order/EXPERIMENT-SUMMARY.json) | Rejected | 9 necessary streams |
| 3 | [Priority/Tilt curve smoothing](03-curve-smoothing/RESULT.md) | Both arms rejected | 224 streams +4259 windows per arm |
| 4 | [Extra causal edge analysis](04-analysis-edge-order/REPORT.md) | Rejected | 2 streams +210 windows |
| 5 | [Two-stage absolute envelope](05-detector-cascade/REPORT.md) | Rejected | 13 streams +630 windows |
| 6 | [Internal Speed quantization](06-speed-quantization/REPORT.md) | Both arms rejected | 26 streams +156 windows per arm |
| 7 | [MPC native precision](07-native-precision/REPORT.md) | Format pass; sensitivity found | 25 new streams;1525 format records;24 engineering comparisons |
| 8 | [Transposed direct formII](08-state-df2t/v2-diagnostic/REPORT.md) | Rejected | 2000 static checks;2 sonic streams +27 windows |
| 9 | [Direct formII](09-state-df2/REPORT.md) | Rejected | 480 static checks;2 sonic streams +27 windows |
| 10 | [Quick Match behavior](10-quickmatch/REPORT.md) | Level-target misses; IDX behavior unverified | 81 functional cases;717 saved-window scores |

The consistent result is that several state realizations remove the large clipping failure (about98% lower error on q2), yet worsen the cold high-gain startup case. Applying these changes alone would introduce measured startup regressions. The tested combined history/energy-order candidate also fails that startup witness.

The native MPC wrapper reproduces the shared core exactly at its exposed values on all 25 new streams. Tiny normalized-float differences from original nominal requests can nevertheless cause peak differences up to1.98. This places numerical stability in the shared core ahead of parameter-rounding workarounds. The387-parameter/state8944 contract is retained.

Quick Match misses the frozen0.1dB level target in several full-wet cases, all tested quietMix35 cases and tested strong-limiting cases. Those are FOCUS functional findings; the installed IDX button algorithm was not measured, so they do not establish a direct IDX workflow discrepancy.

Root independently verified 8,191 final pin checks across 3,665 unique files and rescored 537 recognizable complete saved arrays. The two curve arms alone received all 224/4,259 tests; decisive failures stopped other lanes early as declared. See [machine-readable results](RESULTS.json), [pin audit](ROOT-FINAL-PIN-AUDIT.json) and [saved-audio audit](ROOT-SAVED-AUDIO-AUDIT.json).

Reporting clarification: lane05 has146 new clipped locations, but its total unexpected clipping falls from1,273 to1,198; its427 material regressions remain decisive. Lane08 retains its original extra bit-exact preflight stop and a separate same-source sonic continuation, which fails the actual startup test.

Reference audio, dense arrays and experimental libraries remain private and ignored. FOCUS is not established as sonically or audibly identical to IDX Live.
