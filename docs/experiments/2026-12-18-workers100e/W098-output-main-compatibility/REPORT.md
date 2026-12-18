# W098: Output quantization on current-main Quick Match

**Engineering qualification passes; production and sonic acceptance remain open.** The exact W094 law was integrated into a private copy of main `a880d13`, preserving the current Quick Match implementation and real 387-parameter wrapper. Candidate dynamics SHA256 is `aeb0e82c69ce7752ce279caef97d2ee6c04e2b8bc375e904a31132178d68c15c`.

The physical float32 Output is multiplied by 10 in float32, rounded with `floor(double(scaled)+.5)`, clamped to the legal ordinal range, then reconstructed as float32 `.1*bin`. Actual and counterfactual target gains apply this law before makeup. Counterfactual interpolation uses the quantized manual endpoint amplitudes. Sanitized raw host Output remains the `processedOutput` authority; the settled neutral guard compares against the quantized effective gain. No bank-size, state, wrapper, delay, FIFO or audio-retention change was made. The sole changed source file is `include/focus/dynamics.hpp`; the minimal patch is supplied without replacing the whole header.

| Engineering panel | Result |
| --- | --- |
| All unchanged current-source CTests | 11/11 pass |
| Existing recent-level Quick Match | 72/72 within .1 dB; maximum .0481388603 dB |
| Existing future-window diagnostics | 22 misses retained; not an acceptance gate |
| Fresh off-grid Threshold/Mix/Knee histories | 12/12 within .1 dB; maximum .0343904910 dB |
| Fresh raw neutral / newly requested raw authority | 4/4 and 4/4 pass |
| Exact signed-tie and near-tie anchors | 7/7 pass |
| Additional off-grid strong-clipping histories | 8/8 within .1 dB; maximum .00867687543 dB |

The fresh12 use six fixed Output/Mix/Auto/level configurations at48/96kHz, with non-Output history at1.5s and click at2s. Independently replaying each selected constant Output preserves that entire non-Output history. All endpoint brackets pass; four of these12 actually clip before the click. A separately frozen additive eight-case panel uses Output17.25/23.35, Mix35/100 and both rates, Threshold0→−12 at1.5s. All eight genuinely clip before the event (4,032–287,300 channel samples) and retain independent endpoint brackets. This additive plan was recorded while the public72 test ran, after10 other CTests had passed, before added-case outputs. No model, original test, gate, fallback or outcome-selected retuning was used. All original rows remain.

The compiler's actual `-H` dependency tree proves the unchanged SDK notification test traverses the copied real wrapper's quoted relative include to this candidate header. Its resolved SHA matches the frozen candidate. This explicitly avoids W052's old-header include error. Original SDK metadata/state/ownership tests pass, retaining FreqHeads, FQsg,387 IDs,four programs,statev2/8,944bytes and latency0. Existing24 reset and24 irregular-partition replay pairs also pass.

An initial syntax-only compile lacked the standard `algorithm` header. The error occurred before scientific processing, was retained, and was corrected with the already established explicit macOS SDK/libc++ flags. No candidate/test changes resulted. Final verification rechecks every frozen copied source/harness and original-main pin, and finds no retained audio/array file. Build products and copied source stay private.

This does not resolve W094's11/94 misses under W062's original peak≤1e−6 test, establish exact IDX button behavior, or prove audible identity. The current-main integration has not yet received fresh vendor-reference acceptance, its own full248 waveform replay, new ARM builds, actual native module automation/state panels, MPC CPU/hardware or listening validation. W094's frozen-E056 full248 evidence remains separate. Root should independently review the exact patch and complete those scoped checks before promotion. No production/shared-worktree/Git/vendor/device change occurred.
