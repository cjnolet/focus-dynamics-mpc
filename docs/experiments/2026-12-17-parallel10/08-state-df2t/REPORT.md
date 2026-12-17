# Experiment08: natural DF2T state connection

**Stopped at the frozen engineering preflight. No sonic result.**

All 2,000 fixed-coefficient per-section/full-Shelf impulse and deterministic-random comparisons pass the declared `1e-8` absolute tolerance. Maximum absolute difference is `1.514378900058233e-13`. Impulse onset is frame0 for both implementations; there is no audio FIFO in the changed source.

The worker also froze a stricter bit-exact unity-output check. It reports 2,834,770 nonidentical unity samples despite the tiny overall error. This extra gate was unnecessarily strict for a float64-roundoff equivalence test, but it was frozen before outputs and has not been relaxed. Its failure stops this run. This does **not** demonstrate a material sonic mismatch or failed static transfer equivalence.

Coverage is **0/224 cached full streams, 0/4,259 original named windows, 0/4,483 original records**. q2, cold prefixes, AutoGain, near-unity and conditioned-DC mapped cases are all unrendered. Strict/material/ceiling/zero-energy and nested-mean sonic gates are unevaluated. No fullbank latency claim is made. Static tests cover four sample rates, five cutoffs, five ratios including unity, four individual Qs and the unchanged three-section Shelf; stereo impulse/random signals and reset rounds are included.

Only `include/focus/live_shelf.hpp` differs from exact main14090 in the private source archive. The fixed recurrence is `y=b0*x+s1; s1=b1*x-a1*y+s2; s2=b2*x-a2*y`, with zeroed natural states and no unity short-circuit or state projection. Coefficients, Q/order, geometry, root/gains, detector and control timing remain current main58c4. No alternative was created.

The earlier conditioned scalar DF2T benefit and limited early state studies remain historical evidence, with all limitations/failures unchanged. Their reference maps to `adjust-threshold-r48000`, but that current fullbank case was not run. Vendor architecture and audible identity remain unidentified.

See `FREEZE.json` for the pre-output source/data/helper/gate pins and fixed witness order; `candidate.patch` and `SOURCE-LIBRARY-MANIFEST.json` for exact source/library identity; `STATIC-RESULT.json` and raw stdout/stderr for static outcomes; `REPORT.json` for explicit coverage and failure. All freeze pins reverified unchanged. No production, reference-plugin, device, install, Git index, push or merge actions occurred.
