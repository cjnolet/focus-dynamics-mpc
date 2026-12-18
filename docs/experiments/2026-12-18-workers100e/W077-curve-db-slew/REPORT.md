# W077: fixed physical-range dB slew

Verdict: **REJECT_PROSPECTIVE_TEST**; development eligible: false. One frozen candidate, no fit, sweep or fallback.

The unchanged normalized curve produces the exact original float target. First actual target snaps. Later per-band double dB state moves by at most1800/rate dB per sample, using the existing amplitude helper during travel and the exact original float amplitude at arrival. Small changes finish faster; a36dB change takes20ms. This differs from one/two-pole transport and from event-distance-based fixed-duration ramps. The inspected historical `PRIVATE-TMP/focus-live-curve-ramp-20261216/prepare.py` actually uses one-poles despite its name; NOVELTY.json (`NOVELTY.json`; private evidence) records that source correction.

Measured 24 full streams, 992 original named records and 2 supplemental aliases on the identical W07324-stream panel. Strict losses: 0; material records: 3; clipping count increases: 0. Primary3 means ABS 0.000749271414622→0.000701099147646, RR 0.0647432662931→0.0604933961649, peak 0.0405029524118→0.0389366721114. Primary>=1% ABS/RR with nonincreasing peak: true; panel regression gates: false.

Minimal engineering passes at six rates: first-target/reset/domain, bounded signed slope and independent closed-form checks with frozen numeric budgets. 36 initial-static baseline identities, 18 event/block comparisons and 12 reset comparisons are exact. All24 saved current-baseline arrays and scalar records reproduce exactly before candidate scoring. API latency0 and impulse onset17 are unchanged; curve state begins changing on event sample0. No queue or audio FIFO was added.

Full248 and extended native387/ARM/state/UI/CPU/fresh checks conditional and skipped after panel rejection. Candidate audio was discarded casewise; source/worktrees/Git/reference data/device were untouched. This is nominal CAPI development evidence, without fresh/listening/sonic-identity acceptance.
