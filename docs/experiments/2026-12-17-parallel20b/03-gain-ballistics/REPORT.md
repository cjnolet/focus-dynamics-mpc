# NEW20B03 shaped-gain ballistics

Result: **REJECTED**. The existing analysis, absolute envelope E and nonlinear shaped target remain unchanged. A persistent double gain G starts at1 and follows G += (target-G)*(target<G ? existing attack coefficient : existing release coefficient). Shelves receive float(G). No extra or fitted time constant is introduced.

All eight fixed necessary streams were completed, with 511 original named windows (519 records). All data are previously seen development. Primary manual4 mean ABS: 0.0124827656039→0.00685839612957; decrease 0.0056243694743, target >=1e-6, pass=True.

| Stream | Baseline ABS | Candidate ABS | Strict losses | Material records | Unexpected clip count |
| --- | ---: | ---: | ---: | ---: | ---: |
| auto-active-soft-manual-r096000 | 0.04909554399 | 0.006858388823 | 0 | 64 | 1356→0 |
| auto-active-hard-manual-r048000 | 0.0003835721908 | 0.006858355893 | 0 | 85 | 0→0 |
| auto-active-soft-manual-r048000 | 0.0003724423195 | 0.006778951265 | 0 | 85 | 0→0 |
| auto-active-hard-manual-r096000 | 7.95039173e-05 | 0.006937888537 | 0 | 85 | 0→0 |
| speed-dev-soft-combined-r96000-q2p0 | 0.6674747414 | 0.007985558868 | 0 | 0 | 101302→0 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.1066382807 | 0.182318184 | 0 | 13 | 1273→7895 |
| guard-cold-soft-r044100 | 0.00105752559 | 0.001432389185 | 0 | 30 | 0→0 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.0006062208492 | 0.0005827813066 | 4 | 11 | 0→0 |

Total strict losses: 4; material records: 373; cases with increased unexpected clipping COUNT: 1. All original full and projected windows, aliases, zero-reference flags, clipping samples and bounds are retained privately in RUN.json. Added/removed clipped locations are descriptive; the gate uses per-case count. Case08 first480 and guard44 first882 remain in the original windows. The full224/nested aggregate gates are unevaluated after panel rejection, not passed.

Step-down/up recurrence, reset-to-unity, exact float gain casting, block1/37/128/512 equality, reset replay and zero measured onset/reported latency pass. The source has no audio FIFO. Existing control/curve/Knee laws and coefficient tables are unchanged. All eight baseline full/window scalars recomputed exactly before candidate audio; all frozen pins checked before/after. Only private dynamics source changed. Production tracked source/index remain clean and unchanged at main1d4bb919; MPC387/statev2/8944/UID/FreqHeads/UI/version remain untouched.

The prior10/prior20 results, causal matrix and variants were reviewed; this differs from Priority/Tilt curve smoothing and cascaded/parallel E trackers. No source-identical historical variant was found. This fixed candidate was not retuned. No Waves/reference loads or queries, hardware actions, production edits, fresh acceptance, audible identity or vendor architecture claim occurred.
