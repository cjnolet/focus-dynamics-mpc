# W073: two-pole Priority/Tilt curve transport

Verdict: **REJECT_PROSPECTIVE_TEST**. One fixed candidate, no fit, sweep or fallback. Development eligibility is false; no production acceptance is claimed.

The candidate preserves the exact normalized curve target and snaps both states to the first actual target. Later changes pass through two causal amplitude poles, each10ms, updated in sequence before the original gain law. This differs in order and step slope from the previously rejected one-pole amplitude/dB20ms models. NOVELTY.json (`NOVELTY.json`; private evidence) retains that history and the scoped search.

The fixed24-stream panel includes the default19 and added coherent Priority/Tilt, shape, joint and frequency/enable guards. Measured coverage: 24 full streams, 992 original named records, 2 supplemental aliases. Strict losses: 4; material records: 24; clipping-count increases: 0. All failed records remain in science/RESULT.json (`science/RESULT.json`; private evidence).

Primary3 target means (baseline → candidate): ABS 0.000749271414622 → 0.000602024303604; RR 0.0647432662931 → 0.0514922573526; peak 0.0405029524118 → 0.0389366721114. The>=1% ABS/RR plus nonincreasing-peak target passes: true. All required panel regression/mean gates pass: false.

Minimal engineering passes: first-target snap/reset/domain and independent affine/closed-form checks at six rates; 36 initial-static baseline identities, 18 event/block comparisons and 12 reset comparisons are exact. The24 current-baseline arrays and all scalar records reproduce exactly before candidate scoring. Independent-oracle tolerances were frozen before outputs and actual errors are retained in MINIMAL-ENGINEERING.json.

API latency remains0; neutral and active impulses first emerge on their original sample17 at six rates. Curve float state starts changing on event sample0 in the large-step probe. The reported curve response crossing is causal control smoothing, not signal delay. No queue or audioFIFO was added.

Full248 and extended integration/fresh/ARM tests were conditional and are skipped after rejection. All candidate audio was discarded casewise; no Waves loads, Git/source promotion, hardware action or saved-corpus edits occurred. This is cached-development nominal CAPI evidence, with no listening or sonic-identity claim.
