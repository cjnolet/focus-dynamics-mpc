# Double band-gain storage and analytic sixth root

Rejected at the second necessary witness. The candidate improves q2 but introduces a cold-start regression and increases unexpected clipping in case08. No integration is eligible.

This is an exact-current-main adaptation of prior double/root precision research: commit `14090be`, old0.5.0 crossover geometry and the bounded Knee correction. The earlier nonunity-root guard kept float band gains and table roots, transported the root in double, and failed a cold stream in its69-case study. Its failure remains unchanged. This lane stores the shaped band gains in double, divides adjacent gains in double and calls `pow(ratio,1./6.)`. The shelf coefficients, physical input/output histories, exact unity branch, analysis, envelopes, crossover geometry and other controls stay fixed. The current `const array<float,16>&` public getter refreshes a float view; the387-parameter wrapper, statev2/8,944-byte contract, four programs, UID, branding and version are byte-unchanged.

The source, patch, library, data, helpers, witness order, targets and gates were frozen before candidate output. Each scored baseline was reproduced bit-exact from the normative current-main mapping, and its full/named scalars recomputed exactly before candidate rendering. Original inputs, controls, event boundaries and raw128-frame calls were retained. There was no gain, timing or phase fitting and no reference-plugin load.

| Witness | Baseline | Candidate |
| --- | ---: | ---: |
| q2 full absolute RMS | 0.667474741408 | 0.0121256149841 |
| q2 full relative RMS | 12.1433354926 | 0.220600723399 |
| q2 unexpected clipping samples | 101302 | 0 |
| case08 first480 relative RMS | 0.036800200075 | 0.0436317590069 |
| case08 first480 peak error | 0.273612357676 | 0.303008824587 |
| case08 unexpected clipping samples | 1273 | 1274 |

q2 passes the frozen90% absolute-RMS improvement and zero-unexpected-clipping targets (98.18336% lower absolute RMS). In case08, first480 RR increases0.00683155893 against the0.00184001010 allowance; peak error increases0.02939646691 against0.01368062788. Both original aliases of this same window fail both metrics. The separately declared explicit first480 score repeats those two failures. Unexpected clipping increases by one channel sample under both0.989999 and legacy0.99 thresholds. All seven failure events are retained in `RUN.json`; they are not seven independent windows. No baseline strict pass is lost in the tested coverage.

Engineering passes:480 fixed-coefficient section/shelf comparisons within1e-8 (maximum difference0; these test the unchanged shelf at prescribed ratios), the current float-view API check,16 deterministic variable-block/reset cases at44.1/48/96/192kHz, three default-reset impulse cases, and six original neutral/bypass onset cases. Block sizes1/37/128/512 are bit-exact. Reported latency remains zero and all measured signal onsets remain at their original input frame. This does not establish realtime CPU suitability for per-sample analytic powers or full native/ARM release readiness.

Sonic coverage is **2 full streams plus27 original named windows**, with one explicit prefix duplicate. The frozen early-stop rule leaves coldSoft44.1, AutoGain4, warm Threshold/Speed and near-unity witnesses unrendered; full224 and nested means were not evaluated. All evidence is already-seen development data. No production source, installed plugin, hardware or reference data changed, and no audible identity or vendor architecture is claimed.

Exact patch: `SOURCE.patch`. Scalar outcomes: `RUN.json` and `SUMMARY.json`. Source/library/data pins are in `EXPERIMENT-FREEZE.json`, `SOURCE-MANIFEST.json` and `OUTPUT-PINS.json`.

Candidate dynamics SHA-256: `470cf5c79d4ca68f5e43087042aa5d073a708708881b129e0ea73cc8317510b9`. Library SHA-256: `d6f6257048fa2dbc973d7480913bfe31b25bcb5c3f2326ce0517b70bbce1cae2`. Freeze SHA-256: `05be7442f52d5bec59c37394b944dab59c96649b7673072b791b354d3ef688ca`.
