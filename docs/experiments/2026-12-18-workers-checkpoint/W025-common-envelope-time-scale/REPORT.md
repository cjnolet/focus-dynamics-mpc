# W025 — common envelope time-scale calibration

The registered single-parameter model is **rejected**. The selected global physical time-scale is **2.1633455125515244**, trial13 of16. There is no source promotion or true acceptance claim.

Only the two coefficient-table preparation expressions change: attackTau=Speed×timeFactor×alpha and releaseTau=max(10,2×Speed)×timeFactor×alpha. Alpha is outside the release floor. Original float coefficient storage, Speed interpolation, one-stage absolute-amplitude detector and all other DSP stay unchanged. The physical release/attack tau ratio is preserved; this does not guarantee unchanged rectifier steady response. Alpha1 uses the exact original source and byte-identical immutable current-main library.

The prospectively frozen objective is equal-case mean full-stereo relative MSE over four48k streams: oracle02 MID-only Threshold−42 at Speed1/25, Hard/fast multitone, and Hard Manual automation. All16 evaluations completed: baseline1, bounds0.5/4, then13 fixed golden-section evaluations. The objective falls from0.140346631468 to0.112141055212 (20.097081% improvement). Golden section is a fixed-budget heuristic, not proof of a global optimum. No fitted gain, phase, shift, resampling, omitted samples or per-case model is used.

The default19 union the three W003 analogues has21 unique streams; removing the two canonical training streams leaves19 reserved. Targets are only the reserved44.1/96k analogues; q2 and both strong-limiting guards remain. All742 scalar full/named/alias records retain original bounds, projections, reference-zero flags and both clipping conventions. Target ABS/RR improvements are8.314986%/8.314986%; the frozen target result isTrue.

Protection results: **0 strict losses, 422 material records, 3 cases with increased unexpected clipping (6 convention entries)**. Panel regression gates pass=False. All520 positive-delta records remain recorded. Full248 evaluated=False; means do not override individual vetoes.

Engineering normal and ASan+UBSan validate all16×400 attack/release tables over six rates, coefficient range/monotonicity/interpolation, physical tau-ratio identity, closed-form recurrence samples, fixed/single/irregular blocks, reset, Threshold0 neutrality and signal onset/API0. The original Live dynamics, controls and stability tests also run in both modes; an80-digit Decimal formula independently checks sparse stored coefficients. Detailed counts/errors are in ENGINEERING-RESULT.json. Alpha1 reproduces all four original training full/named scalar scores exactly.

The saved-scalar/source audit independently reconstructs the16 optimizer positions, objective and selected source/library; checks every gate/reference flag and fsum means; and confirms no saved candidate audio. This is a same-worker audit, not a second waveform capture or independent-person scientific review. One draft path-resolution setup error was corrected before the scientific freeze and retained in PREFLIGHT-SETUP-NOTE.json.

No Waves/reference call, production/native-wrapper edit, Git/index action, device action, install or global-plugin change occurred. All audio was processed one case at a time in memory and discarded after scalar scoring. References are seen development/mechanism data; no fresh acceptance, actual387/ARM/state/UI, hardware CPU, listening or audible identity was tested.

PLAN-FREEZE.json SHA `793160c35ae4e0230983d5a151ddf8a6055e1c436cb7543b1588f578c6d10387` precedes all candidate outputs. CANDIDATE-FREEZE.json pins the one chosen model before reserved outputs. RESULT.json is the scalar handoff; reserved-validation/RESULT.json retains every veto and per-case JSON; FINAL-PINS.json seals local/external dependencies after writers close.
