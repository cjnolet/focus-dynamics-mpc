# W076: discrete Priority curve snap precheck

Verdict: **REJECT_HYBRID_BY_ORIGINAL_EVENT_CLASSIFICATION**. The required metadata precheck rules out this fixed hybrid before building or rendering it. This is a completed diagnostic outcome, with no production acceptance.

All four W073 strict losses occur in `unseen-06-near-unity-fractional-priority-r48000`, after the original Priority change **0 → 0.3 dB at frame 33487**. They are the original segment `[33487,64735]` and 5/20/200 ms windows starting at 33487. Shape remains Bell and Priority remains enabled throughout the entire stream; every later control event changes only Priority gain. The segment RR changes from `3.2332111268812088e-6` to `0.0003098109422836592`, and peak from `4.3213367462158203e-7` to `0.0004789978265762329`. These are saved W073 measurements, not new candidate results.

Classification uses original physical controls, bounds and windows, independently checked against `process_controls`, baseline scalar records and W073 per-case scalar records. All 4 strict and 24 material records are retained in FAILURE-CLASSIFICATION.json (`FAILURE-CLASSIFICATION.json`; private evidence); the two categories overlap in two records, giving 26 unique failed records.

| Original stream/event | Event keys or mode | Strict losses | Material records |
| --- | --- | ---: | ---: |
| near-unity, frame 33487 | Priority 0 → 0.3 only | 4 | 2 |
| near-unity, frame 95969 | Priority -0.1 → 0.1 only | 0 | 4 |
| near-unity, frame 189473 | Priority -0.3 → 0 only | 0 | 3 |
| fresh-knee09, frame 16608 | Lo-Shelf → Bell, plus continuous/other controls | 0 | 6 |
| fresh-knee09, frame 184992 | Hi-Shelf → Lo-Shelf, Off → On, plus joint controls | 0 | 3 |
| adjust-priority-tilt 96 kHz, frame 1296000 | Bell → Lo-Shelf, plus continuous curve controls | 0 | 3 |
| fresh-gn07, frame 128389 | Bell → Hi-Shelf only | 0 | 3 |

The two fresh-knee09 cold records `[0,19200]` overlap the later frame-16608 event and are identical-window aliases. They do not establish a failure at initialization. Window/event association is descriptive; joint events do not isolate which changed control caused a residual.

The proposed hybrid would snap both poles on the first curve and on shape/enable changes, otherwise retaining W073's exact two 10 ms amplitude poles. On the decisive near-unity stream the first snap is the same and no later discrete snap condition is ever true. Induction over control boundaries and samples therefore gives the same pole states, active float curve and downstream audio as W073, with zero arithmetic difference under the proposed unchanged operation order. All four strict losses necessarily persist. Discrete snapping could affect the other 15 material records, but cannot satisfy the unchanged all-strict gate.

PLAN-FREEZE.json (`PLAN-FREEZE.json`; private evidence) freezes this metadata decision rule and the sole proposed equations. Existing results were explicitly already seen; no fresh-reference or held-out claim is made. diagnose.py (`diagnose.py`; private evidence) passed syntax/strict JSON checks and verified every original failure's scalar metrics and window metadata. Current source headers/core API and the 387-parameter wrapper are pinned and unchanged. No sample array, audio library, Waves instance, Git state or device was opened or altered by this diagnostic. No candidate source/patch/library or audio file was created. The conditional panel24, full248 and engineering/native/ARM/state/UI/latency studies were correctly skipped rather than rerunning a provably disqualified model. W073 and prior one-pole rejection records remain intact.
