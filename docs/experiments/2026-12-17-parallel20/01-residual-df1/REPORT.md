# Residual DF1 current-main adaptation: rejected

The fixed natural residual DF1 candidate fails the cold-start witness and is not eligible for promotion. No production source, installation, device or reference-plugin change occurred.

This is the historical pure NoID recurrence, not a new state hypothesis. Its shelf source is byte-identical to historical `7c7c37f9…`; that earlier candidate used old Knee dynamics `230db70a…`. This lane applies it to exact current main `14090be`, dynamics `58c4f862…`, which retains old0.5.0 shelf geometry and the accepted bounded Knee correction. Historical0.5.2 NoID trials also used different outer shelf geometry. The complete DSP source therefore differs from those prior trials; their failures remain rejected. Historical source and outputs were not relabeled as current-main evidence.

For each SOS, the only change is stored residual `u=y-x`:

`u[n]=(b0-1)x[n]+(b1-a1)x[n-1]+(b2-a2)x[n-2]-a1*u[n-1]-a2*u[n-2]`, `y=x+u`.

There is no unity branch or state clearing. Reset zeros both input and residual histories. Coefficients, Q, global gain placement, root approximation, shelf bank, detector, control targets, gain smoothing and Mix are unchanged. Only `include/focus/live_shelf.hpp` differs in the private source archive; all MPC387/statev2-8944/four-program/UID FQsg/FreqHeads contracts remain untouched.

The pre-output freeze pins source, library, helpers, all data, order and gates: `440ca73e5b5d91dff05e98ae2bd16dd91bb758149fa23901063717dd60f20552`. Baseline arrays come only from the normative current-main b95 mapping. Re-rendered baseline arrays and recomputed scalar records matched the frozen baseline exactly before candidate scoring. All processing used original physical controls, raw128 calls and event bounds, with no alignment, gain/time fit, resampling, priming or new reference calls.

| Check | Result |
| --- | --- |
| Fixed-coefficient section/full-shelf engineering | 480/480 pass; maximum absolute difference 1.70080838302e-10 versus the frozen1e-8 limit |
| Engineering reset/onset | All static checks, three default impulse/reset checks and six cached neutral/bypass impulse checks pass; reported latency0 and unchanged causal onset |
| q2 fixed target | ABS 0.667474741408 → 0.0121256049884, 98.183361% lower; unexpected clipping101302 →0 at both thresholds |
| Cold case08 first480 RR | 0.036800200075 → 0.043632933513; delta.00683273344 exceeds.00184001010 limit |
| Cold case08 first480 peak error | 0.273612357676 → 0.303013131022; delta.02940077335 exceeds.01368062788 limit |
| Cold case08 unexpected clipping count | 1273 →1274 channel samples at both.989999 and legacy.99, with reference amplitude<.9 |

Unity roundoff in the fixed-coefficient engineering set was measured as0; exact internal unity was not required. The case08 clipping failure is an increased **count**. Its one newly clipped location and zero removed locations are also retained descriptively; a new location alone would not substitute for the count gate.

The saved scalar run retains eight failure entries: RR and peak for each of two original named aliases of the same first480 stereo interval, both additional-prefix metrics, and the count increase at each clipping threshold. These are retained aliases/thresholds, not eight independent physical failures. No baseline strict pass was lost in the completed coverage.

Coverage stops at the second necessary witness as frozen: **2 sonic full streams +27 named windows =29 records**, plus six cached neutral/bypass engineering streams and three synthetic default engineering streams. Guard44 first882, all four AutoGain manual streams, warm Threshold/Speed first-SIDE anchors and the near-unity strict Priority case were frozen but **not run** after the decisive veto. Full224/4259-window coverage and all nested mean gates are unevaluated. All224 cached cases are seen development data; no fresh or audible-identity claim is made.

Review artifacts: [scalar run](RUN.json), [concise scalar summary](SUMMARY.json), [source patch](SOURCE.patch), [history review](HISTORY-REVIEW.json), [prospective freeze](EXPERIMENT-FREEZE.json), [static results](STATIC-RESULTS.json), and final pins (`FINAL-PINS.json`; local artifact omitted). Dense waveforms and experimental binaries remain private. No retuning or fallback arm was executed.

Candidate library SHA-256: `aebf9da1e82930a9b5e4a7ad76a929733054191c05cb701221dd8765d7d63015`. Source patch SHA-256: `cc02b7fd047128171b42030d4d522de36a21423fe22dd48c444df9de6069bc1c`.
