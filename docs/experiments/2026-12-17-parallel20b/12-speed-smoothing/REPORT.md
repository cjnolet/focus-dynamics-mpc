# Speed coefficient smoothing on current main

The fixed candidate is rejected. All46 predeclared streams,948 original named windows and2 mandatory prefixes completed (996 scored records). No full224 replay was authorized by the result.

The13 streams with original Speed automation have mean full absolute RMS error **0.0144563634776 → 0.0153162416019**, an increase of0.000859878124308 rather than the required reduction of1e-7. Relative RMS increases0.0978024402040 →0.102786072867. There are0 strict losses,53 material regressions (3full/50named),115 positive-delta records and2 streams with increased unexpected clipping counts:

| Stream | Baseline count | Candidate count |
| --- | ---: | ---: |
| fresh-knee07-fully-soft-control-guard-r88200 |128|131|
| fresh-knee09-limiting-mixed-guard-r96000 |4292|5459|

All33 constant-Speed streams remain uint32 bit-exact to the authoritative b95 baseline, including all26 canonical `speed_boundary_dev26` anchors (the assigned fractional-Speed panel), q2 and both startup witnesses/prefixes. Twelve automated streams change; the fully bypassed guard stays bit-exact. Preserved strict counts are1full/108named; all22 zero-reference/undefined-RR records per variant retain the original convention. Every original record remains included, including45 correlated or aliased windows. Failures, original bounds/projections and every positive delta remain in RUN.json.

The candidate comes from exact main1d4bb919. Only `include/focus/dynamics.hpp` changes. Original float32 attack/release tables and interpolation expressions produce float32 desired targets. Double current coefficients initialize exactly from the first target after prepare/reset. Later targets retain current coefficients; every sample applies `current += (double(desired)-current)*controlSmoothing` before envelope update, using the existing20ms double smoother. Repeated calls continue settling after a Speed event; the zero-difference/bit-exact argument applies to constant-Speed streams from reset. No physical-Speed smoothing, quantization, audio FIFO, delay, target-law, geometry, Knee, gain/Mix or wrapper change is added. This differs from prior rejected Speed quantization and Priority/Tilt curve smoothing.

The pre-output PLAN-FREEZE SHA256 is `f9b8e877a704eef0dbf7e1487890d2411656f4e25a55f3d184ae2b721292bac5`. It pins exact source/library/transport/equations, all data and the13-target/46-panel order. Baseline renders and scalar recomputation for all46 are exact before candidate corpus outputs. The engineering probe passes79,104 first-target checks,576 subsequent-target hold checks and36,864 per-sample recurrence checks. Generated processing passes20 block-size comparisons and4 resets bit-exactly, with4 measured impulse onset deltas and API latencies of0 at44.1/48/96/192kHz. A separate saved-array audit recomputes1,992 baseline/candidate full/named/prefix metrics; every stored scalar and gate matches, with1,703 consistency checks and1,702 frozen pins reverified. It makes no new render or plugin call.

Coverage is partial: nested193/192,195/194 and199/198 scopes cover41/40 streams;224/223 cover46/45. Complete-scope means are not claimed. The panel was completed despite failure as predeclared; no alternate coefficient transport, tau sweep, retune or case selection followed outcomes. Frozen RUN's `1e7` target-key spelling omits the minus sign; both the frozen numeric requirement and executed comparison are1e-7, unchanged.

The complete source archives preserve the387 ordered MPC IDs,15 controls,4programs,UIDFQsg,FreqHeads,statev2/8944 and version by source identity. This lane does not claim native/MPC compatibility, sanitizer or fresh acceptance beyond its stated checks. No reference-plugin loads, new captures, production edits, installation or hardware action occurred. Main remains clean at1d4bb919. Cached audio, dense arrays and experimental binaries stay private; this development rejection establishes no audible-identity or vendor-architecture claim.

See [scalar summary](SCALAR-SUMMARY.json), [source diff](candidate.patch), [source/library manifest](SOURCE-LIBRARY-MANIFEST.json) and [saved-output audit](SAVED-OUTPUT-AUDIT.json). Final output pins are sealed after all run/audit writers have exited.
