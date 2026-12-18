# W008: signbit-consistent Quick Match quadratic root

**DEVELOPMENT_QUALIFIER_REQUIRES_ROOT_FRESH_IDX_BUTTON_NATIVE_REVIEW**. This is a development qualifier only. No production source, Git, plugin, reference host or device was changed.

The candidate changes exactly one W005 expression: `B>=0` becomes `!std::signbit(B)`. At negative-zero B, the branch now agrees with `copysign` and selects the positive root `q/A`. The 300 ms EMA, current smoothed Mix, covariance equations, guards, makeup, E056 shelf and processing remain unchanged. `branch-only.patch` is the one-line difference; `candidate.patch` contains the complete integration delta from current main24b2344. W005 remains rejected and immutable.

PLAN-FREEZE.json SHA256 `a17b74eb7718f44102ece0aa2ed3a6baca9bc38dc12e0f649729be5ef6bb6a93` pins equations, candidate library, sources, the exact675 Decimal fixtures,40 inputs/order, original controls/windows and gates before processing. No sweep or fallback occurred.

| Check | Result |
| --- | --- |
| Decimal fixtures, normal and ASan+UBSan | 675/675 each;0 math failures; maximum error 2.4977e-10 dB |
| Root branch scope | 54 negative-zero rows repaired;621 nonzero/positive-zero rows bit exact |
| Engineering | 7 guards,reset,3 partition-rate pairs,zero process/click allocations and API latency0 pass |
| Conditional unused-button replay | 248/248 E056 output hashes exact |

| Stationary32 | E056 ratio | Signbit covariance |
| --- | ---: | ---: |
| First-click passes <=0.1 dB | 16/32 | 32/32 |
| Third-click passes <=0.1 dB | 16/32 | 32/32 |
| First-click mean absolute error,dB | 0.473245086275 | 0.00107738523072 |
| Third-click mean absolute error,dB | 0.245445009957 | 0.000964876159587 |

All32 stationary programs were independently endpoint-bracketed before click replay. Mix35 first-click mean absolute error changes from 0.944857784302 to 0.00052226462076 dB. Every unchanged functional gate passes: no lost stationary first/third0.1dB pass, no stationary absolute-error increase above0.02dB, no added future-window clipping, onlyOutput mutations, finite/ranged controls, exact paired pre-click hashes and API latency0.

The40 programs use the same11-second inputs, raw128 calls shortened only at original control/click bounds, clicks5/7/9s and pooled stereoRMS windows[6,7),[8,9),[10,11)s, retaining clipped samples. Only128-frame scratch audio and scalar accumulators are retained. All40 candidate full-output hashes equal W005 on this inventory; the new54 repaired Decimal rows exercise its previously missed negative-zero case. This separates the defect repair from the already-observed functional benefit.

The8 nonstationary diagnostics remain separate. First-click failures: [{"case": "diagnostic-02-r44100-threshold_step_at_click1", "error_db": -0.5582788033172982}, {"case": "diagnostic-06-r96000-threshold_step_at_click1", "error_db": -0.5687827420044621}]. All8 pass0.1dB after the second and third clicks. The Threshold-step misses remain limits of the unchanged estimator around changing compression state; they are not waived into actual IDX-button equivalence.

The conditional248 unused-button replay retains every original/named record and exact E056 raw output hashes, with zero strict losses, material regressions or clipping increases. No candidate audio corpus was saved. This only establishes button-unused engineering compatibility, not new waveform identity.

Fresh reference acceptance, the installed IDX button algorithm, actual387-parameter native/ARM/state/UI compatibility, hardware CPU/roundtrip behavior and listening/audible identity remain untested and root-owned. No added audioFIFO, copied host delay or intentional latency was introduced.
