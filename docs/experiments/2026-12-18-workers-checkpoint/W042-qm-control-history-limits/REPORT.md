# W042: Quick Match after recent control changes

**The unchanged W031 65-node model does not satisfy the prospective full-control-history recent-level hypothesis on this panel.** It passes 18/24 reachable past-EMA checks: first click 2/8, second 8/8, third 8/8. Four first-click past passes from accepted E056 are lost after Auto Gain or paired Knee/Threshold changes. W031 separately corrects all six E056 past misses in the joint Priority/Tilt/Mix programs. This is a completed scope diagnostic, not authorization to label the behavior an implementation bug or to repair it without establishing the intended user semantics.

PLAN-FREEZE.json SHA256 `cc8775f18dee0021bd0a4293ee8413b70489eb4c4a6d5c662d84799270e5e568` was sealed before any synthetic, endpoint or button output. Exact W031 `dynamics.hpp` remains `f75a66223a5c12a7da1dbbe5a185551c9f154402c4673aae554849febae9c603`; all eight headers, W031/E056 libraries and original processing arithmetic are unchanged. No alternate model, fit, sweep, parameter retuning or case replacement was used.

The eight programs are four control-event families at 48 kHz, each changing once 50 or 600 ms before the first 5-second click. Initial Output is −6 dB throughout. Threshold-only changes Hard/Manual −12→−30 dB; Auto Gain toggles Manual→Auto at Hard −30; paired Knee/Threshold changes Auto Hard −18→Soft −30; the joint family changes Priority 0→+12, Tilt −4→+6 and Mix 35→81 at Soft/Manual −24 with a fixed 320 Hz Bell handle. Other controls are fixed in PLAN-FREEZE.json. No non-Output control changes at a click.

Every program uses the same frozen unclipped stereo multitone plus bounded seeded counter-noise, generated from absolute sample indices into 128-frame scratch buffers. Its pooled RMS is 0.1721383788, actual absolute peak 0.4289314747. Levels, phases, frequencies, integer noise equations and seed 420061337 were metadata-selected before outputs, without normalization or fitting. All full-stream input hashes agree: `80e484cc70b57b50db4f3cd8e73d03d037d87db8c45a0851e643a93f286447e4`.

## Fixed recent and future results

Errors are output minus input in dB. Past values come from a fresh constant-selected-Output replay of the entire original non-Output control/input history before the actual click. Future values are the actual button stream over [6,7) seconds. All 24 past and all 24 future targets are independently bracketed by legal constant Output endpoints −30/+24, completed for both models and sealed before any button run.

| Control change | Lead | E056 first past | W031 first past | W031 first future |
| --- | ---: | ---: | ---: | ---: |
| Threshold only | 50 ms | +0.0000013 | +0.0000003 | −4.6272133 |
| Threshold only | 600 ms | +0.0000011 | +0.0000004 | −1.1677782 |
| Auto Gain on | 50 ms | +0.0000007 | **−4.3102086** | −0.0172643 |
| Auto Gain on | 600 ms | −0.0000001 | **−0.4641456** | −0.0172643 |
| Knee + Threshold | 50 ms | −0.0000002 | **−5.1972665** | **−8.1955593** |
| Knee + Threshold | 600 ms | +0.0000002 | **−2.1343265** | **−2.7868007** |
| Priority + Tilt + Mix | 50 ms | −2.4153927 | **−0.1120200** | **−1.7194095** |
| Priority + Tilt + Mix | 600 ms | −3.9219453 | **−0.1726994** | **−0.3468475** |

The ±0.1 dB recent gate fails on the six bold past values. Across first/second/third clicks at 5/7/9 seconds, E056 recent passes are 6/8, 6/8, 6/8 and W031 passes are 2/8, 8/8, 8/8. W031's second maximum absolute past error is 0.0253051241 dB; third maximum is 0.0000316382 dB. E056's repeated joint-control past errors remain −2.38882/−0.49083 dB for the 50 ms program and −1.15226/−0.21387 for 600 ms.

Future results are separate. E056 passes 12/24 future checks, W031 18/24. All six W031 future misses occur after the first click: the two Threshold programs, two paired Knee/Threshold programs, and two joint programs in the table. All second/third future checks pass; no candidate future pass from E056 is lost. Neither model clips in any measured future window, and all samples remain included. Both .989999 and legacy .99 counts, every sum, peak, bracket, error, positive/negative result and pass loss are retained in scalar JSON. The two original W031 Threshold-step-at-click first-future misses remain −0.5582788033 dB at 44.1 kHz and −0.5687827420 dB at 96 kHz in PRIOR-THRESHOLD-FUTURE-MISSES.json; their original records were pinned and reduced without rerendering.

Auto Gain illustrates why the objectives cannot be interchanged: first-click W031 matches future content within 0.018 dB in both programs while missing the full-history past objective by 4.310/0.464 dB. Conversely, Threshold-only matches the past essentially exactly while missing the first future window by 4.627/1.168 dB. A user's desired A/B after adjusting parameters must identify which history/current-setting interpretation is intended before a corrective model is selected.

## Analytic branch and bank history

All 24 W031 commands use authority 1, its unchanged analytic branch. The independent scalar audit reconstructs the current-blend covariance quadratic, float32 current makeup, clipping-loss cell and actual stored float32 Output. All selected commands agree. Each selected analytic cell has clipping-loss EMA around 1e−19, far below the unchanged `1e−6*inputPower` cutoff (about 2.95e−8 at the first click), so bank interpolation is not selected.

The bank itself retains the actual non-Output control history. Its −30/+24 dB node powers agree with independent constant-Output endpoint replays at every click, maximum absolute power difference **1.47043149e−8**, below 1e−7. Interpolating that history-aware bank at the actual chosen command predicts the six first past failures to within 0.010 dB. Thus the observations constrain the analytic current-makeup/current-blend shortcut's validity under historical control changes; they do not indicate lost bank history or a command-storage error. These diagnostics do not prescribe a fallback or alter the model.

## Verification and coverage

Processing uses fresh cores and original raw 128-frame calls shortened only at the single declared event and 5/7/9-second boundaries. Each selected float32 Output is independently held constant from frame zero in fresh original C API and review-API cores; all other original controls, the full procedural input, unity reset gain and unchanged 20 ms smoother remain. No Quick Match call occurs in the replay. The independent raw-float meter uses `P += (1-exp(-1/(48000*.300)))*(0.5*(L²+R²)-P)` in binary64, with no extra priming, reset, alignment, resampling, fitted gain, clipped-sample omission, FIFO or copied host delay.

All **32,256,000** C API/review channel samples compare bit-exactly. All 48 actual commands mutate only Output, remain finite/legal and return the stored value. All paired non-button endpoint and pre-click full hashes are exact, every reported API latency is zero, all FPCR scopes restore their prior state and all audio is finite. A separate per-block closed-form EMA agrees with the raw recurrence to at most 1.48769885e−14 power. Core input EMA agrees exactly; maximum raw-float versus unrounded core output-power difference is 1.40617731e−8. The synthetic clipped fixture independently verifies exponential weighting and ten clipped channel samples. The standard-library-only scalar audit passes **1,634 checks**, importing no DSP or runner helper and decoding/rendering no audio.

Coverage is 8 programs × 2 fixed models: 32 endpoint streams, 16 button streams, 48 selected-command past review streams and 48 independent C API parity streams. There are no audio files, dense sample vectors, transient input files or retained audio corpus; only scratch buffers are discarded casewise. No production/source model, Git/index, native wrapper, device, UI, Waves/reference, install or restart action occurred. The lane contains no candidate DSP patch because no model was changed.

This completed diagnostic has scientific hypothesis failure and no setup failure or partial coverage. It establishes neither a vendor button algorithm nor full sonic, audible, native-387/state/ARM, onset, hardware UI or MPC CPU acceptance. Exact W031's earlier steady-control results and existing future failures are preserved. Root owns semantic acceptance and any next prospective experiment.
