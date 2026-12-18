# W057: remove unused counterfactual clip-loss work

**QUALIFIED_SCOPED_CPU_OPTIMIZATION_ROOT_REVIEW**. Root owns source integration and acceptance. This is one fixed CPU optimization on exact W046, independently qualified for scoped recent-level matching by W052. No model was added or tuned.

Candidate `dynamics.hpp`: `09c1ac073dc414636a7048c2504f7dbc743ae92281af552cd4ff1dbac774f149`. Exact W046 baseline: `b251bfd60661a45092b06a14e023cc822e6fa1cc53b8f983bf8d5d45b1abbc33`. Plan froze before outputs as `e170c56134d018601621db7fa5561007ee9d93d1dbad9105892a546a5ff5e804`; compiled libraries were separately sealed before the first render in `BUILD-FREEZE.json`.

`SOURCE-USE-PROOF.json` finds only the member declaration, reset write, and self-recurrent update in executable source. The local loss calculation feeds only that update. The patch deletes exactly those four pieces. The always-bank selector, bank gains/powers/targets, all analytic calculations, covariance moments, guards, audio arithmetic, smoothing, and latency remain byte-preserved. Object storage falls from 247232 to 246712 bytes: exactly 520 bytes.

Fixed parity and engineering coverage:

- W046: all 72 click programs / 216 Output commands, 96 selected-output past streams and 16 legal-endpoint streams. Every audio hash, Output command, retained bank state, guard, statistic, meter and scalar result matches exactly. The deliberately deleted debug `clip_loss` slot is the only excluded field; its ABI placeholder returns zero. No acceptance gate was relaxed.
- W052 new32: all 32 endpoint and 32 native programs reproduce the saved scalar rows exactly, including 96 Output commands, callbacks/guards and 48628800 actual native/core channel samples.
- Actual 387-parameter native75: paired W046/candidate modules built with identical clang O3 flags; all 75 programs, 225 commands, guards, notifications, saved-state/reset behavior, audio hashes and 103608300 compared channel samples match exactly. The source wrapper is unchanged (`c76266d...`). Saved W052 SDK-result equality: True.
- Button-unused 248: every fixed-index full-stream SHA256 is identical to accepted E056.
- Normal and ASan+UBSan engineering both pass seven guards, six rate/partition comparisons, all 64 interpolation cells, finite audio, reset of moments and retained bank state, zero process/click/reset allocations and zero API latency.

The fixed local Mac microbenchmark used one process, E056/W046/candidate C API calls, rotating order, two warmups and nine trials of 96,000 frames per program at 48 kHz. Preparation and allocation occur outside timing; fixed procedural 128-frame scratch inputs and identical copies/calls are included. No dense input/output corpus was saved. All individual trials and ranges are in `BENCHMARK.json`.

| Program | W046 median ns/frame | Candidate median ns/frame | Candidate/W046 | Candidate/E056 |
| --- | ---: | ---: | ---: | ---: |
| Neutral | 636.811 | 590.457 | 0.92721 | 1.31953 |
| Active partial Mix | 639.228 | 594.122 | 0.92944 | 1.31182 |
| Limiting | 641.903 | 597.267 | 0.93046 | 1.31534 |

These are bounded desktop microbenchmark measurements, with concurrent machine activity visible in the trial ranges. They are not MPC CPU or hardware suitability measurements. The bank still costs more than E056; this patch only removes its unused loss accounting.

All W046/W052 recent-history scope and future-content failures remain unchanged. The original W046 failed fixed numerical gate and W052 replacement numerical review remain intact in their original lanes. No Waves/reference calls, fresh sonic/perceptual acceptance, new ARM build, UI/version/state-format change, device action, Git mutation, or production edit occurred. No audio files or sample vectors were written. `unused-loss-only.patch` applies to exact W046; `candidate.patch` is the full alternative against E056/current-main-base DSP. Apply one appropriate patch, never both.

Exact commands, original stdout/stderr, source-use proof, strict scalar results, final source/library pins and a separate standard-library source/scalar audit are retained. No scientific, setup or reporting failure has been erased.
