# True Butterworth12 top analysis: rejected (partial)

One fixed candidate replaces only band15's detector highpass with six TPT SOS using Q_k=1/(2cos((2k+1)π/24)), k=0…5. It preserves the original prewarped lower edge (16016.644122844031 Hz), unit high-frequency gain, all other bands and disabled/fallback cases. This is true Butterworth12, distinct from prior BW6 squared. No cutoff/tau/init fitting or fallback arm.

**Rejected at the fifth necessary stream:** q2 unexpected clipped channel samples increase **101,302 → 101,303**, at both the current .989999 threshold and legacy .99 threshold (reference magnitude<.9). The new sample is frame76427, channel1: baseline-0.989964425564, candidate-0.990000009537, reference0.00485396618024. Count increase, rather than merely a new location, is the decisive gate.

Coverage is **5 full streams +426 original named windows =431 records**. Zero strict losses and zero material RR/peak regressions occur within this coverage. Thirty positive-delta records and16 zero-energy/undefined-RR records are retained. The four Manual primary mean ABS target passes: 0.012482765603871 → 0.012441759019717, a decrease4.10065841542e-05 ≥1e-6. This target does not override the clipping veto.

| Full stream | ABS RMS baseline → candidate | Relative RMS baseline → candidate | Peak baseline → candidate |
| --- | --- | --- | --- |
| auto-active-soft-manual-r096000 | 0.0490955439878 → 0.0490954327686 | 3.59303131195 → 3.59302317243 | 1.00278172269 → 1.00278172269 |
| auto-active-hard-manual-r048000 | 0.000383572190841 → 0.000307025400882 | 0.0273262932327 → 0.0218729781113 | 0.0324135124683 → 0.026949301362 |
| auto-active-soft-manual-r048000 | 0.000372442319494 → 0.000299096241833 | 0.0271362617287 → 0.0217922439949 | 0.0297431200743 → 0.0247027873993 |
| auto-active-hard-manual-r096000 | 7.95039173033e-05 → 6.54816675962e-05 | 0.00568813399888 → 0.0046849075164 | 0.00831279158592 → 0.00700394809246 |
| speed-dev-soft-combined-r96000-q2p0 | 0.667474741408 → 0.667475617701 | 12.1433354926 → 12.1433514349 | 1.33259925246 → 1.33259925246 |

Before candidate outputs, all224 current-main arrays reproduced all4,483 baseline scalar records exactly using the normative prediction manifest. All723 frozen pins remain unchanged. The frozen order was Soft96 Manual, other three Manual, q2, case08 first480, coldSoft44 first882, warm Threshold/Speed firstSIDE, near-unity Priority. Replay stops at q2: later witnesses and all224 mean scopes are **not evaluated**. No full224 or fresh acceptance claim.

Engineering passes: five top-band impulse/analytic frequency comparisons have maximum absolute complex-transfer error6.42132305194e-15 against the prospective1e-8 bound. All139 other/disabled-band impulse comparisons are bit-exact to baseline, including lower-rate top-band disabled fallbacks. All21 whole-core impulse checks across seven rates and bypass/neutral/active modes have signal onset0 and reported latency0. Causal detector phase/ringing is frequency-dependent control behavior, distinct from adding audio delay. No audio FIFO is introduced.

Only private archived `include/focus/live_analysis.hpp` changes. Dynamics, audio shelves, envelope, gain, controls, MPC387/statev2/8944 and production source remain unchanged. No reference-plugin loads, new captures, device actions or publication. Broader native/ARM/sanitizer/fresh acceptance was not performed after the veto. No sonic or audible identity established.

Candidate analysis SHA-256: `407d18bd1932df3d879c9fe0f8676c8fd0b45a3576ced2d3265add756ae625e5`.
Candidate library SHA-256: `12df3bed56ed0cfa1337a811393ab5306d130643b719cb6160077fd49378c2e1`.
Freeze SHA-256: `9b2d2c191073337fed5d80ab57a533129705e618c4b6931a0e7d72a558bcd109`.

`SUMMARY.json` is the portable scalar handoff; `RUN.json` retains every scored full/named scalar and failed gate. `candidate.patch` is the frozen source delta. `ENGINEERING.json` retains analytic and onset results. `FINAL-PINS.json` seals the reporting and output evidence. Dense arrays, binaries and reference paths remain private.
