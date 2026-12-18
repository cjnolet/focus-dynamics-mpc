# W078: constant amplitude Priority/Tilt curve slew

Verdict: **REJECT_PROSPECTIVE_TEST**. One candidate, no fit, sweep or fallback. Development eligibility is false; no production acceptance is claimed.

The original normalized float target remains unchanged. First initialization snaps exactly; later amplitude state advances by at most `(10^(18/20)-10^(-18/20))/(.020*sr)` each sample and clamps to the exact original float target on arrival. The physical36dB Priority span defines the one global rate. Small continuous moves finish faster naturally. This differs from prior exponential/two-pole/fixed-duration transport and W077's DB-coordinate slew; NOVELTY.json (`NOVELTY.json`; private evidence) records the review.

The fixed24-stream panel replays original controls, bounds and windows, including the original near-unity0→0.3 Priority event at33487 and the3 Priority targets. Coverage: 24 full streams, 992 original named records, 2 supplemental aliases. Strict losses: 0; material records: 1; clipping-count increases: 0. Every failure remains in science/RESULT.json (`science/RESULT.json`; private evidence).

Primary3 means baseline→candidate: ABS 0.000749271414622→0.000717205611062; RR 0.0647432662931→0.0619354760939; peak 0.0405029524118→0.0389366721114. The>=1% ABS/RR and nonincreasing-peak target passes: true. All panel regression/mean gates pass: false.

Minimal engineering passes: independent80digit Decimal rate and operation-count closed-form budget, finite/noovershoot/rate checks, exact static targets/arrival/reset, meaningful small and bidirectional large continuous changes plus mid-ramp retargets at6rates. At48kHz the small0→0.3 step reaches all16 exact targets on sample 2, and the continuous-18→+18 step on sample 345. API latency is0 and neutral/active impulse onset stays at17. Control state first changes on the event sample0; its arrival time is not audio latency. 36 static baseline identities, 18 variable-block and 12 reset comparisons are exact. All24 baseline streams/scalars reproduced exactly before candidate scoring.

Full248 and extended integration/fresh/ARM checks were conditional; Remaining full248 and extended native387/ARM/state/UI/CPU/fresh acceptance intentionally skipped after panel rejection. No candidate audio was retained and no Waves, Git, production source, device or existing array was changed. This is seen cached-development nominal CAPI evidence, with no sonic-identity claim.

The sole material record is the original Tilt **0→4 dB** event at frame432048 in `adjust-priority-tilt-r48000`, window `[432048,432288]` (post5ms). RR rises `0.04996484205→0.05592387921`, delta `0.005959037159` above its unchanged `0.002498242202` gate. Peak rises `0.001416025683→0.001696554013` within its material gate. This is event association, not isolated proof of the cause. FAILURE-CONTEXT.json (`FAILURE-CONTEXT.json`; private evidence) preserves exact scalars and original controls.
