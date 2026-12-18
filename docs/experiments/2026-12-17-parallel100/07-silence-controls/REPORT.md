# Silence-dependent inner-control experiments E031–E035

Five distinct state-clock hypotheses were frozen on main f0 before candidate outputs. All five are rejected. No production source, Git index, reference plugin or device was changed. D01 and D06 are seen development data; these results establish neither vendor architecture nor audible identity.

All five replayed the fixed 72-case canonical panel (Common8 plus every input-selected initial-silence case), all36 seen D01 startup streams and all36 seen D06 headroom/gain streams at actual exposed controls. Each retained all original windows, paths, zeros and clip counts. No candidate qualified for the prospectively conditional full224 extension.

| ID | Held inner smoothers | Soft h0 RR reduction | Strict losses* | Material records* | Clip cases | Result |
|---|---|---:|---:|---:|---:|---|
| E031 | Drive until first stereo activity | 62.5354% | 1 | 1103 | 2 | Rejected |
| E032 | Drive + amplitude until stereo activity | 62.5354% | 1 | 1103 | 2 | Rejected |
| E033 | Drive + amplitude + Knee until stereo activity | 62.5354% | 253 | 1963 | 3 | Rejected |
| E034 | Drive + amplitude on every exact stereo zero | 62.5354% | 1 | 1103 | 1 | Rejected |
| E035 | Drive + amplitude until first MID activity | 62.5354% | 1 | 1202 | 2 | Rejected |

*Record counts include overlapping path/window aliases and are not independent failures. RUN.json retains each record and exact scope.

The 50% Soft first-tap target is met, so initial control advancement is relevant to that narrow mismatch. It fails broader acceptance: initial freezing shifts hard-compression startup and automation responses, worsens canonical/Common8 means, and can increase existing filter instability/clipping. Holding Knee adds many strict losses including independent D06 active cases. The cold case08 starts nonzero and remains bit-exact; the change does not repair its known stable-realization startup discrepancy.

Each candidate passed the independent iterative smoother-state oracle, first-event same-sample activation, nonfinite-input sanitization, reset, block1/37/128, exact-silence gap, input/output onset and zero-API-latency tests at44.1/48/96/192k under normal and ASan+UBSan builds. Common8 raw37 and raw128 outputs are bit-exact. Zero added audio staging/FIFO was used. Saved-array audit rechecks all720 full streams and scalar full metrics.

Storage constraints are retained transparently: initialization stopped before source creation under the 4GiB guard; execution later stopped at E035 after three canonical streams. RESUME-FREEZE.json pins the original logs/error/partial outputs, preserves engineering results and source/model/panel/gates, and checks the first outputs bit-exact before reusing them. No after-result model change or scope fallback occurred.

Private licensed arrays, binaries and dense reference results remain local. Individual patches are review artifacts, not accepted changes. FINAL-PINS.json seals all lane files and referenced logical output arrays after writers close.
