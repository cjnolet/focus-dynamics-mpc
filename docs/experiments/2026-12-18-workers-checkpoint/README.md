# IDX Live matching: 48-worker research checkpoint

This records **48 completed distinct workers in an ongoing 100-worker campaign**. It is not a completed 100-worker batch. Each worker owns a measured experiment; cases, trials, assertions and root acquisitions do not inflate that count. Workers 49 onward continue in resource-bounded batches.

No additional DSP qualifies for production in this checkpoint. PR10 already merged the MPC Quick Match host-notification repair. Earlier Quick Match qualifications are retained alongside the later clipping and control-history failures that limit them. W046 corrects all 24 tested recent-history matching checks, but its frozen numerical validator fails 16 DC streams (maximum 1.5894e-12 versus 1e-12); its conditional full regression and sanitizer work was withheld. A separate numerical-analysis experiment may investigate that validator without changing the original verdict. W047 and W048 improve selected compression targets but fail per-record regression protections.

The leading unresolved work remains active compression and parameter interactions, including Auto Gain, fast/deep dynamics, Priority/Tilt, limiting and bypass transitions. FOCUS retains zero added audio latency. There is no claim of exact or audible equivalence, new MPC installation, hardware CPU validation or listening acceptance.

See [worker dispositions](WORKERS.json) and the original reports below. Original study verdicts can be narrower than the root disposition because later experiments add evidence; the root disposition governs promotion. Setup failures, corrections, failed gates and deferred coverage remain explicit.

Publication policy: owned text, scalar reports, research code and patches only. No input/reference/output audio, dense sample vectors, binaries, raw state chunks, SDK implementation or private filesystem paths are included. Long numeric vectors are replaced with an explicit length/hash record. Private links are marked. Paths in research scripts are sanitized, so these are audit sources; complete licensed-reference replay also requires private data and the user's installed reference. Ordinary repository tests generate and discard transient samples casewise. Research patches must not be applied wholesale.

The publication audit checks directly sealed included artifacts and records original/published hashes. It does not assert a new waveform replay or a complete audit of every historical private dependency.

| Worker | Experiment | Original study verdict |
| --- | --- | --- |
| W001 | [heavy forensics](W001-heavy-forensics/REPORT.md) | See complete study result |
| W002 | [bypass identify](W002-bypass-identify/REPORT.md) | See complete study result |
| W003 | [fast dynamics](W003-fast-dynamics/REPORT.md) | SUPPORTED_FIXED_DIAGNOSTIC |
| W004 | [state transport](W004-state-transport/REPORT.md) | REJECT_FIXED_TRANSPORT |
| W005 | [quickmatch quadratic](W005-quickmatch-quadratic/REPORT.md) | REJECT_PROSPECTIVE_FUNCTIONAL_GATES |
| W006 | [floor calibration](W006-floor-calibration/REPORT.md) | REJECT_NO_USEFUL_RESERVED_IMPROVEMENT |
| W007 | [bypass model](W007-bypass-model/REPORT.md) | REJECT_TRAINING_MATERIAL_REGRESSIONS |
| W008 | [quickmatch signbit](W008-quickmatch-signbit/REPORT.md) | DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_IDX_BUTTON_NATIVE_REVIEW |
| W009 | [edge direction](W009-edge-direction/REPORT.md) | NOT_SUPPORTED_BY_REGISTERED_GATE |
| W010 | [bypass gain clock](W010-bypass-gain-clock/REPORT.md) | REJECT_CURRENTMAIN_MATERIAL_AND_CLIPPING_REGRESSION |
| W011 | [early late discriminator](W011-early-late-discriminator/REPORT.md) | PRIMARY_EARLY_DOMINANCE_NOT_SUPPORTED |
| W012 | [quickmatch native](W012-quickmatch-native/REPORT.md) | WORKFLOW_OR_ENGINEERING_GATE_FAILURE |
| W013 | [bypass wet target latch](W013-bypass-wet-target-latch/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W014 | [bypass nested ceiling](W014-bypass-nested-ceiling/REPORT.md) | REJECT_FIXED_NESTED_CEILING_CANDIDATE |
| W015 | [attack scale calibration](W015-attack-scale-calibration/REPORT.md) | REJECT_GLOBAL_ATTACK_SCALE_CALIBRATION |
| W016 | [bypass output only latch](W016-bypass-output-only-latch/REPORT.md) | REJECT_CLIPPING_REGRESSION_AND_ROOT_MECHANISM_CONTRADICTION |
| W017 | [qm notification snapshot](W017-qm-notification-snapshot/REPORT.md) | DEVELOPMENT_WORKFLOW_ENGINEERING_QUALIFIER_REQUIRES_ROOT_REVIEW |
| W018 | [bypass detector history](W018-bypass-detector-history/REPORT.md) | SCIENTIFIC_REJECTION_OF_REFERENCE_HISTORY_INVARIANCE |
| W019 | [bypass detector pause](W019-bypass-detector-pause/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W020 | [quickmatch independent acceptance](W020-quickmatch-independent-acceptance/REPORT.md) | REJECT_COMBINED_CANDIDATE_HOST_STATE_OWNERSHIP_BLOCKER |
| W021 | [bypass pause latch interaction](W021-bypass-pause-latch-interaction/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W022 | [wet state homotopy](W022-wet-state-homotopy/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W023 | [quickmatch limiting witness](W023-quickmatch-limiting-witness/REPORT.md) | REJECT_STRONG_CLIPPING_FUNCTIONAL_HYPOTHESIS |
| W024 | [qm latest notifications](W024-qm-latest-notifications/REPORT.md) | DEVELOPMENT_WRAPPER_ONLY_ELIGIBLE_PENDING_INDEPENDENT_ROOT_REVIEW |
| W025 | [common envelope time scale](W025-common-envelope-time-scale/REPORT.md) | REJECT_COMMON_ENVELOPE_TIME_SCALE_CALIBRATION |
| W026 | [qm clipped counterfactual bank](W026-qm-clipped-counterfactual-bank/REPORT.md) | REJECT_FIXED_COUNTERFACTUAL_BANK |
| W027 | [bell temperature calibration](W027-bell-temperature-calibration/REPORT.md) | REJECT_BELL_TEMPERATURE_CALIBRATION |
| W028 | [qm bank error decomposition](W028-qm-bank-error-decomposition/REPORT.md) | PAST_BANK_INTERPOLATION_ADEQUATE_ON_FIXED24_FUTURE_ERRORS_REMAIN |
| W029 | [qm wrapper independent regression](W029-qm-wrapper-independent-regression/REPORT.md) | INDEPENDENT_WRAPPER_ONLY_ACCEPTANCE_RECOMMENDED |
| W030 | [low frequency time exponent](W030-low-frequency-time-exponent/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W031 | [qm dense bank boundary](W031-qm-dense-bank-boundary/REPORT.md) | RECENT_OBJECTIVE_DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_REVIEW |
| W032 | [detector scale calibration](W032-detector-scale-calibration/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W033 | [capped low frequency time](W033-capped-low-frequency-time/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W034 | [envelope frequency pivot](W034-envelope-frequency-pivot/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W035 | [compression exponent calibration](W035-compression-exponent-calibration/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W036 | [qm recent native acceptance](W036-qm-recent-native-acceptance/REPORT.md) | RECOMMEND_SCOPED_RECENT_AB_ACCEPTANCE |
| W037 | [steady side spectrum](W037-steady-side-spectrum/REPORT.md) | ANGULAR_DOMINANCE_NOT_SUPPORTED |
| W038 | [autogain scalar mechanism](W038-autogain-scalar-mechanism/REPORT.md) | See complete study result |
| W039 | [qm recent public regression](W039-qm-recent-public-regression/REPORT.md) | RECOMMEND_PUBLIC_REGRESSION_AND_EXACT_W031_SCOPED_RECENT_AB_PATCH |
| W040 | [interior rms observable](W040-interior-rms-observable/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W041 | [constrained low release pair](W041-constrained-low-release-pair/REPORT.md) | NO_USEFUL_IMPROVEMENT_BASELINE_WINNER |
| W042 | [qm control history limits](W042-qm-control-history-limits/REPORT.md) | CONTROL_HISTORY_SCOPE_LIMIT_FOUND |
| W043 | [band gain ripple smoothing](W043-band-gain-ripple-smoothing/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W044 | [modulation error direction](W044-modulation-error-direction/REPORT.md) | EXCESS_RADIAL_MODULATION_NOT_SUPPORTED |
| W045 | [detector envelope ripple filter](W045-detector-envelope-ripple-filter/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W046 | [qm always bank history](W046-qm-always-bank-history/REPORT.md) | REJECT_ALWAYS_BANK_HISTORY |
| W047 | [constrained ripple filter strength](W047-constrained-ripple-filter-strength/REPORT.md) | REJECT_PROSPECTIVE_TEST |
| W048 | [log gain ripple smoothing](W048-log-gain-ripple-smoothing/REPORT.md) | REJECT_PROSPECTIVE_TEST |
