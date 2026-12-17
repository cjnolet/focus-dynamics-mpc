# Native boundary canonicalization: rejected

The fixed candidate restores original-nominal core bit parity on its first witness, but worsens cached-reference quality versus the **old actual native505 output**. It is rejected. Format improvement does not waive the sonic gates.

On `stress-f2-r096000-s0`, two normalized-SIDE records fail the unchanged material gate:

| Original window | Old native RR | Candidate RR | Old peak | Candidate peak |
| --- | ---: | ---: | ---: | ---: |
| segment-0, frames0–230400 |0.6136620224|0.7333062910|6.0340951064|7.5150936443|
| post-first200ms, frames19200–230400 |0.6439144413|0.7694585990|6.0340951064|7.5150936443|

Unexpected ceiling channel samples (`abs(output)>=.989999`, `abs(reference)<.9`) increase **15175→15186**. The legacy `.99` count is also retained in the scalar results. There are zero strict-pass losses. The full stereo RR slightly improves45.39175134→45.38595962, which does not override the named-window or clipping failures.

The predeclared early veto stops after **1 of25 full streams,24 named windows,25 of1525 records**. The remaining24 streams and global mean scopes are untested. Before any candidate audio, all25 old native outputs and all1525 cached-reference metric records were verified against the frozen prior native study. No new reference load or capture occurred; all evidence is already-seen development data.

## Fixed candidate and preserved contract

For physical SDK getter value `p`, `q=round(double(p)/step)*step`; pass `float(q)` to DSP only when `abs(double(p)-q)<=4*float_epsilon*(physical_max-physical_min)`. Otherwise pass `p`. This is a numerical experiment, with no case-specific laws or parameter sweeps.

Prospectively verified display steps are Output/Threshold/Priority/Tilt0.1dB, Speed0.1ms, Frequency1Hz and **Mix1%**. Mix's actual constructor specifies zero decimal places and the UI uses that display; the initial0.1% assignment shorthand was corrected before freeze with root approval. The exact table and tolerances are in `SUMMARY.json`.

Only the native wrapper's values immediately after getters changed. Its eight core headers, stored controls, IDs, state and UI source remain unchanged. In the completed stream, Priority changes6.9999990463→7 and frequency1300.00024414→1300 at the DSP boundary; the stored values retain their original bits. The other five tested continuous values are unchanged. These two tiny joint corrections produce the reference regression; this study does not isolate either control individually.

Candidate raw audio is uint32-bit-identical to both original-nominal b95 core and the core at canonicalized values. All25 original projected records are also exact, checked as uint32 for float32 and uint64 for float64 projections. Old native versus original-nominal full RR/peak was0.002123380820/0.010967493057; candidate error is zero.

Native engineering passes:25732 direct helper checks;19 meter-aware SDK host checks with0 warnings/failures;387 ordered IDs;15 persistent plain/normalized controls bit-identical to old native;4 programs;UID FQsg;FreqHeads;version505;statev2/8944bytes. All reported latencies and measured input/reference/oldnative/candidate/nominal/core SIDE onsets are zero. These checks do not establish MPC CPU performance or hardware behavior. No ARM build was required after rejection; no deployment occurred.

## Provenance and reporting

Source baseline is main`14090be2b0d0f14ff5ecdd95071d424c13d2b05a`, dynamics`58c4f862…`. The source archive is private, with a reviewable `wrapper.patch`. `PLAN-FREEZE.json` pins the exact equation/table/source/module/data before candidate output; `EXECUTION-FREEZE.json` pins the runner. All502 protected pins remain unchanged.

Two harness-reporting interruptions are preserved. A pre-audio oracle initially expected positive zero instead of C++ `round`'s negative zero. Then the first render completed but reporting requested a uint32 field for float64 SIDE projections. Additive correction freezes retain both failures and the same first audio arrays. A second saved-array implementation confirms raw uint32 and projected uint64 bit equality and recomputes the material/clipping failures. No candidate source, table, tolerance, sonic gate or saved audio changed. This same-agent audit is not independent fresh validation.

`SUMMARY.json` is the scalar handoff. `RUN.json` retains every scored record and actual getter/boundary values locally. `SAVED-ARRAY-BIT-AUDIT.json` records the exact-bit recheck; `SOURCE-MODULE-MANIFEST.json` and final pin files retain hashes. Private references, arrays, state chunks and binaries remain local. No source promotion, fresh acceptance, vendor architecture or audible identity is claimed.
