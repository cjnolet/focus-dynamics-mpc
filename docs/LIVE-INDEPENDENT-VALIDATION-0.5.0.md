# Independent Live-engine validation, 0.5.0 preview

The preview removes the old engine's common signal delay and targets the installed **IDX LIVE Intelligent Dynamics Stereo** component. The causal engine reports zero samples and begins processing an impulse on its input sample. It is closer to Live on the frozen comparison set, but it is not sonically identical.

Eight independently prepared active holdouts reduce mean relative waveform RMS error from **0.105746 to 0.060921**, a **42.4% reduction**, against FOCUS 0.4.2 after removing only that baseline's declared delay. Mean peak error falls from **0.049904 to 0.033560**. These are sample-error metrics, not a perceptual similarity percentage. All eight active holdouts still fail strict identity.

Four fresh control/range cases pass the strict whole-stream check. They cover quiet Output, Mix, strong output clipping, and over-unity Bypass/Mix 0. The latter is bit-identical over its entire stream. Actual signed VST3 replay agrees with the frozen core within about 1.04e-6 peak error; all reported latencies are zero. The actual native wrapper is bit-identical to the core in 96 automation replays and retains manufacturer FreqHeads, UID FQsg, all 13 IDs/order, four programs and the 239-byte version-2 state.

## What was frozen

The independent plan specified twelve new procedural inputs, original physical controls and exact event frames before reference capture. It includes 44.1/48/88.2/96 kHz, both knees, Speed 3/47/240 ms, Auto Gain, Bell/Lo-Shelf/Hi-Shelf Priority, Tilt, partial Mix, cold and later signal onsets, and mixed automation. Eight cases exercise active dynamics; three isolate Output/Mix/clipping; one checks over-unity Bypass/Mix 0 routing.

The candidate source/binary, baseline binary, all predictions, capture host and parameter helper were pinned before the installed reference was loaded. Every physical request used its exact public normalized conversion and an independent exact-value parser before audio. Normalized readbacks were retained. A new headless instance processed each case at 128 frames, with shortened blocks only at the frozen event boundaries.

The candidate adds and removes **zero audio samples**. The 0.4.2 comparator removes only its declared 1343 samples at 44.1/48 kHz or 2687 at 88.2/96 kHz. That common delay is never inserted into the new engine. There is no fitted time/phase alignment, per-case gain correction, altered parameter request or excluded failure.

## Acceptance and retained regressions

Strict checks require both relative RMS and peak sample error at most 1e-4. Before capture, acceptance required:

- Active mean relative RMS at most 65% of the old baseline and lower mean peak error.
- No individual full-stream or fixed 0.2-second event-window increase larger than `max(0.02, 25% of the old error)`, checked independently for RMS and peak.
- All three isolated control cases strictly passing over full streams and every event window. The over-unity case also required each segment's final 50 ms to pass strictly; its full stream passed too.
- Preservation of all ten previous baseline Live strict passes, zero added signal latency, and implementation/integration checks.

All frozen gates pass. Two full-stream fresh regressions remain visible. The fast Hard case raises peak error from 0.085449 to 0.101889 while improving RMS. The Priority-shape automation case raises RMS from 0.000167 to 0.000248 and peak error from 0.000259 to 0.000651. One gain/Mix/Auto automation event window also raises relative RMS from 0.014492 to 0.016663 while its full stream improves. Each increase stays within the prospectively frozen material-regression gate. This does not make those cases identical.

The earlier 37-case set informed model selection and is a development set. It contains five retained sample-peak regressions against 0.4.2 despite substantially lower mean RMS. It must not be described as an independent holdout or reduced to passing averages alone.

## Latency, phase and implementation

The signal path uses causal analysis filters and a cascade of sixth-order Butterworth shelves, with fixed analog numerator crossovers and moving poles. It contains no audio FIFO or copied standard-IDX offset. Its implementation is an original analytic model; no captured reference audio or impulse table is embedded.

Independent core checks cover 120 impulse cases across 8/44.1/48/88.2/96/192 kHz and blocks of 1/37/128/511 frames, including 48 conditioned active Hard/Soft cases with confirmed gain reduction. All onsets are zero. Neutral and Bypass peaks are zero. Active peak position is measured separately rather than forced to zero; these probes also peak on the input sample.

Causal filtering still changes phase and transient shape. An independent reproduction of 60 conditioned local phase/group-delay points agrees with a finite-difference calculation within 8.8e-6 samples. Under a 125 Hz carrier, sampled values range roughly −4.05 to +5.09 ms for Live and −4.10 to +5.10 ms for FOCUS. These frequency-dependent values are distinct from common plugin latency. The analysis uses a known input frame and a tapered local impulse response; it neither fits nor inserts a signal offset. A dynamic processor's carrier phase and the finite tail window limit interpretation. Actual MPC analog I/O roundtrip is not measured.

Normal and ASan/UBSan core runs pass 20,995,298 assertions, including exact partition/reset/in-place checks over 1,221,410 channel values. Instrumented prepared processing, reset and Quick Match make zero C++ new/delete calls. This instrumentation does not claim arbitrary DSO malloc interception. Independent analytic checks cover 64 analysis-filter cases, 80 shelf cases and 1,000,001 sixth-root lookup values.

The native desktop simulator passes 20 checks and averages about 1.30% of one desktop core at 44.1 kHz, with a 4.80% worst observation. This meets the frozen 3% average desktop gate. It does not establish an MPC hardware deadline or CPU load. The new DSP has not been installed or tested on an MPC device.

## Provenance and remaining scope

Independent replay verifies all 24 frozen fresh predictions bit-exactly and independently rerenders/rescores both versions for the ten preserved strict cases, covering 9,811,524 replayed or rescored channel values. The [sanitized scalar report](measurements/2026-12-16-live-0.5.0-independent-summary.json) records every case, source/binary pins, acceptance criteria and evidence hashes. Final package hashes and complete format-build results are recorded separately.

One historical harness metadata error is retained transparently: `cached-benchmark-v1.json` kept a stale v0 scope/source-freeze label from a copied harness. Its actual binary is the immutable v1 binary `171a5b98…`; `candidate-v1/FREEZE.json` and `COMPARISON-v1.json` identify the correct v1 freeze `0cae1249…`. This independent replay pins and rerenders that actual v1 source/binary. Historical JSON is preserved.

Hard transients, neighboring detector bands, Priority/Tilt, switching histories and exact Quick Match behavior remain matching work. The earlier 0.4.2 native Quick Match audit does not certify the new Live engine's exact one-click response. Reference PCM, raw arrays and recovered impulse responses remain local and ignored; this document and its scalar report contain none of them.
