# IDX limiter release research (deferred)

The isolated gain smoother is a 64-sample peak hold followed by 27- and 38-sample boxes at 44.1/48 kHz. At 96 kHz these become 128, 54 and 75 samples. Speed 1/10/400 is identical in this path. The recovered raw ceiling is 0.98855555; an isolated spike reaches 0.9898819 after smoothing.

A private fitted release prototype passes the strict waveform gate on all 27 isolated spike, pair, amplitude and rate probes. Across the existing eight ceiling probes, mean relative RMS error improves **0.003544 → 0.001353**, but maximum sample error worsens **0.33604 → 0.34374**, and several small high-frequency errors regress. None of those eight ceiling probes passes the strict gate.

Release depends on recent signal history. After the same peak is held for one sample, raw gain returns `0.1223 → 0.2909 → 0.5616 → 0.8215 → 0.9592 → 1`. After 8192 samples it returns `0.1223 → 0.2579 → 0.4181 → 0.5227 → 0.5634 → 0.5754 …`. Only 8/12 plateau probes pass. A slower envelope or another history-dependent release state remains unresolved, so the prototype is **not integrated**.

Numerical results, per-comparison errors, source hashes and local audio hashes are in the accompanying JSON. The full local evidence and reproducible sources are preserved under the ignored `measurements/limiter-research-20261215/` directory. Run its `build_and_compare.py` and `fit_forward.py` using the project Python environment; both were rerun successfully from that durable copy. New reference captures remain local. This research does not establish sonic identity.
