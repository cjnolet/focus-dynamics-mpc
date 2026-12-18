# W027 — Bell normalization temperature calibration

The one-parameter calibration is **rejected**. Selected T=40 dB (stored float 40), trial2/16. No production change or true acceptance is claimed.

The only source delta replaces all three existing Bell normalization temperature literals together. The original Gaussian width, shift, gain and LUT, Priority/Tilt shapes, separate Tilt normalization term, shelf-mode20dB normalization, threshold, detector, synthesis and control path stay byte-identical. At Priority0/Off, combined and Tilt-reference sums are identical and their ratio is exactly1, preserving the Tilt-only curve. This is distinct from prior alternate Bell geometry and precision experiments.

The prospective metadata rule finds71 Bell joint programs. Training is the required pt-dev-bell-dc-joint-r48000 and the lexicographically first other48k eligible program, accept-end03-mixed-low-high-r48000; selection used input/control metadata only. The objective uses equal-case mean FULL relativeMSE, all original frames/channels, no fitted gain/time/phase/alignment or window selection. Baseline T plus10/40bounds and13golden evaluations total16. Objective 0.204508655187 → 0.202175013263 (1.141097% improvement). This fixed-budget heuristic does not establish a global optimum.

The selected candidate was frozen before reserved rendering. Default19 plus all other Bell joint programs, deduped minus training, yields84 reserved streams;69 Bell joint targets. All2719 original/full/named/alias records across18704402 stereo frames are retained, including q2, original SIDE projections and reference-zero flags. Target ABS/RR fractions improved=0.156505%/0.143798% (>=1%each required); peak fraction=0.132092%. Target passes=False.

Unchanged safeguards find **0 strict losses, 129 material records, 6 cases with increased clipping (12 convention entries)**. Panel regression gates pass=False; full248 evaluated=False. All540 positive-delta records remain recorded. Specific failures veto aggregate means. See reserved-validation/RESULT.json for all case/window details.

Basic engineering passes=True: all16trial libraries build (the baseline reuses its exact original binary), selected curve grid3600 rows/57600 amplitudes finite and positive;3120 Priority0/Off/shelf rows exact to baseline. Synthetic input/output onset remains31 and API latency0 at44.1/48/96/192k. Only scalar curve normalization changes; filter/detector/state topology and phase rules are unchanged, but redistributed per-band gains can alter composite causal phase. No audioFIFO or copied delay is added.

Full analytic/block/reset/sanitizer engineering was prospectively conditional on scientific qualification; see CONDITIONAL-ENGINEERING.json if it ran. Scientific rejection does not need those additional compatibility costs. AUDIT.json reconstructs the optimizer positions/objectives/selected source and all saved scalar gates separately, without rerendering or loading references. This is same-worker verification, not an independent reviewer.

All candidate audio was casewise in memory then discarded. No audio arrays/files, new Waves/reference calls, Git/index/production source edits, device actions, native wrapper or hardware changes occurred. References are seen development; no prospective fresh acceptance,387/ARM/state/UI/listening or audible identity claim is supported.

PLAN-FREEZE SHA `2e53f552db63d63c1f119b995de6ec8677c95e54864fa77f2ba5a633da39ddc5`; exact selected candidate/source/library are in CANDIDATE-FREEZE.json. RESULT.json is the scalar handoff; FINAL-PINS.json seals the lane after writers close.
