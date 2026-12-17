# IDX limiter history research (deferred)

The older isolated-release prototype remains separate from this follow-up. It passed all 27 isolated spike, pair, amplitude and rate checks but failed to model sustained release. It was never integrated.

Thirteen new held-peak captures vary amplitude and duration at 44.1, 48 and 96 kHz. Their slow tails are consistent with a **1 ms exponential release**: gain grows by approximately `exp(1/(sampleRate * 0.001))` per sample. History changes the gain reached before that tail; a single gain-only release law cannot explain it.

A new shared model splits attenuation into fast and slow gains. Its fitted slow attack is about **251 ms**; the fast map varies by sample rate. It uses no per-duration table and was fitted only to isolated/held-peak data. The compiled model improves plateau and additional history probes, but fails broader validation: across the existing eight ceiling cases, mean relative RMS error worsens **0.003544 → 0.016510** and maximum sample error worsens **0.33604 → 0.40215**. Isolated-probe accuracy also regresses from the older prototype. The model is **rejected**, and the production 0.2.3 limiter remains unchanged.

The accompanying JSON retains all 60 compiled comparisons: the original 47 already include the eight ceiling probes, plus 13 new history cases. No procedural music holdout was used for fitting. These results do not establish sonic identity.

Licensed audio, frozen candidate/baseline sources, capture/fitting scripts and a source-only archive are preserved locally under ignored `measurements/limiter-history-20261215/`. Its `build_and_compare.py` successfully rebuilt and reran all 60 cases from that durable copy; `analyze_history.py` reproduces the release-tail evidence. The slow-history attack and interaction with continuous peaks remain unresolved.
