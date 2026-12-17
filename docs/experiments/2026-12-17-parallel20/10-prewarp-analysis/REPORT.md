# Detector prewarp branch ablation

Both prospectively fixed arms are rejected on the first necessary witness, `auto-active-soft-manual-r096000`. Each rendered one full stream and all105 original named windows. Neither proceeded to the other three warm manual streams or later witnesses; the four-stream meanABS target and complete224 means remain unevaluated.

| Arm | Full ABS error | Full RR | Material records | Unexpected clipping count |
| --- | --- | --- | --- | --- |
| Endpoint/fallback analog only | .049095544 → .050750229 | 3.5930313 → 3.7141285 | 12 | 1356 → 1432 |
| Interior bandpass analog only | .049095544 → .022544180 | 3.5930313 → 1.6498839 | 2 | 1356 → 264 |

The endpoint arm replaces only endpoint/fallback `tan(πf/sr)` with `πf/sr`; interior cutoff prewarp remains unchanged. The interior arm changes only bandpass lower/upper cutoff prewarp. The existing fullanalog macro is off. Band count, order, envelopes, shelves, state, controls, MPC wrapper and version remain unchanged. Both source patches are included.

The interior arm improves the full-stream metrics and clipping count but fails RR and peak limits on both original normalized-SIDE aliases over `[264000,288000]`. Their RR rises .294363598 → 4.214442620 and peak9.979064226 → 64.231220901. These are projected quantities; they do not denote raw audio output peaks. The endpoint arm has12 material named regressions and increases unexpected clipping by76. Neither arm loses a baseline strict pass in its measured coverage.

Before either candidate, all224 full and4259 named baseline scalar metrics recomputed exactly, and ten necessary complete streams from the newly built exact14090 baseline matched the authoritative cachedb95 arrays bit for bit. Each arm passed96 filter configurations and24672 independent analytic/state-space complex response comparisons (maximum error1.011e-13 endpoint,9.590e-14 interior; frozen bound1e-8). All84 endpoint-arm and17 interior-arm unaffected filter impulse responses were bit-exact to baseline over8192 samples each. Sixteen whole-DSP onset/latency checks were zero. Those engineering passes do not override the sonic vetoes.

Source is the exact merged14090 baseline in private archives. The original controls, full frames, raw128 calls, event boundaries and projections were preserved. No alignment, gain/time/phase fitting, new references, plugin loads, production edits, installation or promotion occurred. These cached cases are seen development data and establish no audible identity or vendor architecture.

Historical limitation: the inherited assertion that an older fullanalog experiment failed could not be corroborated by a located report in the shared research root. The source macro alone is not evidence of a measured outcome. The two branch isolations here have their own frozen source and results.

`SUMMARY.json` lists every material failure and scalar outcome. `EXPERIMENT-FREEZE.json`, private per-arm runs, engineering/preflight records and `OUTPUT-PINS.json` retain the reproducible local audit. Reference audio, dense output arrays, binaries and private paths must remain outside the public report package.
