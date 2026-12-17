# Edge-analysis cascade: rejected (partial)

Fixed global candidate: cascade a second identical existing BW6 analysis chain on bands 0 and 15 only. This is BW6 squared, not a claim of true Butterworth12 or IDX architecture. All interior analysis and audio/control laws retain exact main `14090be2` behavior.

**Result:** stopped at the frozen decisive guard after two of four designated Manual streams: **212 original records = 2 full + 210 named**. The four-stream primary mean gate was not evaluated. No full224 acceptance claim.

| Full stream | ABS RMS baseline → candidate | Relative RMS baseline → candidate | Peak baseline → candidate |
|---|---:|---:|---:|
| auto-active-hard-manual-r048000 | 0.000383572190841 → 0.000305678559735 | 0.0273262932327 → 0.0217770270049 | 0.0324135124683 → 0.026849463582 |
| auto-active-soft-manual-r048000 | 0.000372442319494 → 0.00029781025046 | 0.0271362617287 → 0.0216985462687 | 0.0297431200743 → 0.0246248841286 |

The full-stream improvements do not override six material relative-RMS regressions on the Soft release where MID returns to zero. Both aliases of the full release interval are retained. Zero strict losses and zero new unexpected clips occurred in the completed records.

| Failing original window (quantity) | Bounds | Relative RMS baseline → candidate | Delta |
|---|---|---:|---:|
| release-SIDE-only (mid) | [132000, 144000] | 0.00659901283721 → 0.0343337531963 | +0.0277347403591 |
| step3-MID0 (mid) | [132000, 144000] | 0.00659901283721 → 0.0343337531963 | +0.0277347403591 |
| step3-first20ms (mid) | [132000, 132960] | 0.00649047060256 → 0.0142938065469 | +0.00780333594429 |
| step3-first50ms (stereo) | [132000, 134400] | 0.00721894588699 → 0.00827184404929 | +0.0010528981623 |
| step3-first50ms (mid) | [132000, 134400] | 0.00659873430249 → 0.0343102421378 | +0.0277115078353 |
| step3-first100ms (mid) | [132000, 136800] | 0.0065990127091 → 0.0343337512565 | +0.0277347385474 |

Material gate: delta relative RMS > max(0.001, 5% of baseline) + 1e-10, or delta peak > max(0.001, 5% of baseline) + 1e-8. These six exceed the RR gate.

All 224 current-main saved arrays reproduce all 4,483 frozen baseline scalars exactly before candidate rendering; historical `case.prediction` fields were never used. All 716 frozen pins remain unchanged. Completed streams are finite with actual CAPI latency readbacks of 0. 8 zero-energy/undefined-RR records and 19 positive-delta records remain in the report.

The two 96 kHz Manual streams, warm Threshold first-SIDE guards, endpoint controls, case08/coldSoft/q2 and remaining224 replay were not rendered after the decisive veto. Full engineering tests were not run. No new Waves loads, reference queries, device actions, production edits or publication. No fallback arm or parameter sweep.

Candidate dynamics SHA-256: `d35eaf5d0fa3a2f19dd82f397c260cea916024203ee0d0b0181b75801b0d03d9`.
Candidate library SHA-256: `58ceedb6ab691546c98cccb7e9d701284ac981176d0a2a8fad3eb8e8f556ff9a`.
Freeze SHA-256: `a68e0ccfb00c2a874ac8c57b932b5709c344b42254398a3e489ab15c20e83619`.

Artifacts: `RUN.json` contains every original completed scalar/window and all failures; `SUMMARY.json` is the compact structured handoff; `candidate.patch` is the exact source delta; `OUTPUT-PINS.json` pins source/data/library/output evidence. `FINAL-PINS.json` additionally pins this report and execution records.

First tool call timed out during saved-baseline preflight before ANY candidate output; retained ATTEMPT01-PREFLIGHT-TERMINATED.json. Exact frozen runner then retried unchanged and completed; no model/data/gate adaptation.
