# Cached reference and current-main signal-onset audit

**Result: zero measured first-signal delay in all 105 defined stereo/MID/SIDE paths for both IDX LIVE and current-main b95.** Raw nonzero and the separately frozen `abs(value)>1e-8` crossing each give exactly 0 frames (0 ms). No positive or negative onset delta occurred. Six gain-fixture MID paths are undefined because the input remains exactly zero; both outputs also remain exactly zero there.

This is a read-only audit of 37 prospectively selected canonical224 cases at 44.1, 48 and 96 kHz, all already seen development data. There was no plugin load, render, new reference query, DSP change, alignment, sample shift, normalization, gain/phase fit or correlation search. It supports the no added whole-signal delay requirement for the tested paths; it does not certify sonic identity.

## Selection and method

The [plan](PLAN-FREEZE.json) was sealed before loading reference or b95 output samples. Selection used inventory family/name and inputs only: all six latency, four live-side-impulse, thirteen threshold_step_first_side, two steady_endpoint_first_side, heldout-active08, three cold_soft_onset, two qualifying warm_SPEED2 and six qualifying warm_GAIN6 cases. All other 187 cases were excluded prospectively by scope. Warm Speed sole-SIDE-pulse declarations and exact-zero prefixes were verified from inputs. Gain fixtures qualified through declared and verified identically zero MID.

Saved float32 channels were promoted to float64. Raw MID is `(L+R)/2`, SIDE is `(L-R)/2`; stereo onset is the first frame where either channel is nonzero. Raw onset uses `abs(value)>0`; the 1e-8 crossing is reported separately. Each output frame is compared directly with its own input event. Entire prefixes, rather than short neighborhoods, were counted. Full scalar zero/nonzero counts, prefix peaks, event-sample values and separate signal-modification onsets are retained in [SCALAR-RESULTS.json](SCALAR-RESULTS.json).

For each output, all 42 nonempty input-defined prefixes are exactly zero: 1,121,048 projection-frames checked, longest 192,128 frames. All prefix nonzero counts and peaks are zero. The other 63 defined paths begin at frame 0 and supply immediate-feedthrough evidence without a nonempty silent prefix. The smallest absolute output value at a defined input event is 0.0014884211123 for IDX LIVE and 0.0014884239063 for b95, well above 1e-8.

## Exact event coverage

Every finite entry below is simultaneously the input, reference and b95 first raw nonzero frame and their first 1e-8 crossing. Thus every finite output-minus-input delay is 0 frames / 0 ms. `none` means an identically silent input/output projection.

| Case | Rate | Stereo | MID | SIDE |
| --- | ---: | ---: | ---: | ---: |
| live-neutral-impulse-r44100 | 44100 | 4427 | 4427 | 4427 |
| live-bypass-impulse-r44100 | 44100 | 4427 | 4427 | 4427 |
| live-neutral-impulse-r48000 | 48000 | 4817 | 4817 | 4817 |
| live-bypass-impulse-r48000 | 48000 | 4817 | 4817 | 4817 |
| live-neutral-impulse-r96000 | 96000 | 9617 | 9617 | 9617 |
| live-bypass-impulse-r96000 | 96000 | 9617 | 9617 | 9617 |
| live-side-impulse-t0-a0.015625-r48000 | 48000 | 0 | 0 | 48000 |
| live-side-impulse-t0-a0.0078125-r48000 | 48000 | 0 | 0 | 48000 |
| live-side-impulse-t-30-a0.015625-r48000 | 48000 | 0 | 0 | 48000 |
| live-side-impulse-t-30-a0.0078125-r48000 | 48000 | 0 | 0 | 48000 |
| heldout-active-08-soft-mid-side-onset-r96000 | 96000 | 21024 | 21024 | 21024 |
| cold-repro01-soft-auto-r44100 | 44100 | 0 | 0 | 0 |
| cold-repro02-soft-manual-r48000 | 48000 | 0 | 0 | 0 |
| cold-repro03-soft-auto-r96000 | 96000 | 0 | 0 | 0 |
| first-side-step-offset0000-a0250-r48000 | 48000 | 0 | 0 | 24000 |
| first-side-step-offset0060-a0250-r48000 | 48000 | 0 | 0 | 24060 |
| first-side-step-offset0084-a0250-r48000 | 48000 | 0 | 0 | 24084 |
| first-side-step-offset0085-a0250-r48000 | 48000 | 0 | 0 | 24085 |
| first-side-step-offset0086-a0250-r48000 | 48000 | 0 | 0 | 24086 |
| first-side-step-offset0090-a0250-r48000 | 48000 | 0 | 0 | 24090 |
| first-side-step-offset0128-a0250-r48000 | 48000 | 0 | 0 | 24128 |
| first-side-step-offset0256-a0250-r48000 | 48000 | 0 | 0 | 24256 |
| first-side-step-offset0512-a0250-r48000 | 48000 | 0 | 0 | 24512 |
| first-side-step-offset1024-a0250-r48000 | 48000 | 0 | 0 | 25024 |
| first-side-step-offset2048-a0250-r48000 | 48000 | 0 | 0 | 26048 |
| first-side-step-offset4096-a0250-r48000 | 48000 | 0 | 0 | 28096 |
| first-side-steady-initial-a0250-r48000 | 48000 | 0 | 0 | 24000 |
| first-side-steady-final-a0250-r48000 | 48000 | 0 | 0 | 24000 |
| first-side-linearity-offset0085-a0125-r48000 | 48000 | 0 | 0 | 24085 |
| gain-composition-a-r48000 | 48000 | 0 | none | 0 |
| gain-composition-b-r48000 | 48000 | 0 | none | 0 |
| gain-composition-c-r48000 | 48000 | 0 | none | 0 |
| gain-composition-a-r96000 | 96000 | 0 | none | 0 |
| gain-composition-b-r96000 | 96000 | 0 | none | 0 |
| gain-composition-c-r96000 | 96000 | 0 | none | 0 |
| warm-threshold-speed10-r48000 | 48000 | 0 | 0 | 192128 |
| warm-threshold-speed40-r48000 | 48000 | 0 | 0 | 192128 |

The three cold_soft_onset streams already have nonzero MID and SIDE at frame 0. Their later declared SIDE impulses have prior SIDE history and are not treated as first-ever SIDE events. The six gain fixtures supply zero-MID leakage checks, not six invented zero-latency MID measurements.

## Host and source cross-check

[Host evidence](HOST-EVIDENCE-REVIEW.json) verifies original capture-manifest/reference hashes, all seven capture groups, all 37 final reference API latency readings (all zero), 148 original segment before/after readings (all zero) and 170 b95 before/after readings (all zero). Original neutral/bypass host logs also report zero onset and peak delay for all six latency fixtures. The original Pedalboard ten cases and heldout-active08 log final latency only; the remaining 26 C++ cases log before/after each segment.

The pinned direct C++ hosts create a fresh component per stream, process raw 128-frame blocks shortened at the original control boundaries, and copy each output back to the same frame index. Conversion scripts read the full raw float32 stream, reshape to the original frame count, and save it without trimming or shifting. The original Pedalboard host uses a fresh IDX LIVE instance, a full-length call with `buffer_size=128, reset=False`, and saves the returned full-length array. The observed impulse and later first-SIDE events corroborate the API reports rather than relying on API latency alone. No standard IDX capture was substituted for IDX LIVE.

Current-main source is exact commit `14090be2b0d0f14ff5ecdd95071d424c13d2b05a`; its active LiveDynamics source has zero latency methods and computes each current input sample through causal shelves and mix directly. The historical lookahead peak-limiter header is present in the source tree but is not included or invoked by this active LiveDynamics path. The actual b95 saved-output mapping, not historical inventory `case.prediction`, was used. No source or wrapper was changed.

## Limits and disposition

First-signal feedthrough can rule out a common whole-audio FIFO delay on these observed paths. It does not identify detector/control latency, every internal component path, later filter group delay, dynamic attack/release timing, or untested parameter combinations. Filter phase, signal-modification onset and a Hard/Soft difference onset are distinct from audio FIFO latency. The saved output-minus-input modification onsets are descriptive only; no attack or Hard/Soft latency was inferred. Host block processing is also distinct from audio-interface/DAW/device buffering, which this offline audit does not measure.

The assigned onset target passes with no failed observed onset checks. This lane proposes no candidate; common sonic regression gates are not re-scored and no model is promoted. The 37 cases remain development evidence, not fresh acceptance. Private audio, absolute-path input/source pins and the private source archive must remain local; this report, scalar results and sanitized host evidence contain no audio or private absolute paths.

## Reproducibility pins

Plan SHA-256: `b1ff7fa56fe71d7dee23e4afd95af1ac681e2ed19b66389e609cd137ba9f40e2`. Audit script SHA-256: `765c1a14f5eb4483c33564cd2453a420ee7261decf8440026c89866bc6eed47f`. Scalar results SHA-256: `157c3c9e0c1a8e88c2209c9dfeedc956407e265d8d20e3d83e2f5b6f1f993355`. b95 CAPI SHA-256: `b95a63a145d0fcbc8566ea1e4121d06e21177aaf1b6c10dc470dcbcbf209f2cd`. Current dynamics header SHA-256: `58c4f8620dea4dc4a523f289d8ef76be67834e1222bdfb02a19556260e4cd2a9`.

The original plan records 454 source/input/reference/b95/host pins verified both before and after the cached audit. OUTPUT-PINS.json (`OUTPUT-PINS.json`; local artifact omitted) seals the final local artifacts; its external absolute-path map and the plan are private provenance. Methods are in audit_onsets.py (`audit_onsets.py`; local artifact omitted); `freeze` performs input-only selection, `audit` verifies the frozen files and computes scalar onsets. Both phases refuse to overwrite existing results. seal_report.py (`seal_report.py`; local artifact omitted) adds only report and existing-host checks.
