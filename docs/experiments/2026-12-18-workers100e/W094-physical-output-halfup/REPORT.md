# W094: direct physical-domain half-up Output bins

**The fixed law qualifies for fresh and current-main integration review.** It passes the newly preregistered common gates on the seen W062 cache, then all fixed canonical regression gates on248 streams. This is no production or fresh acceptance and does not establish sonic identity.

After actual bipolar public inverse, clamp the physical float32 Output, compute `scaled=float32(p*10.f)`, `b=floor(double(scaled)+.5)`, and `Q=float32(.1*b)`. Clamp b to[-300,240]. Only manual Output is quantized, before makeup; source gain table, unity reset and20ms smoother are unchanged. There was one frozen law, with no sweep, tolerance exception or fallback. Unlike W093 min-origin addition, this preserves the small physical bias at+0.249999046 and−1.250000596; unlike W059 ties-away, it maps the exact−3.75 tie upward to−3.7.

| Cached neutral stream | New full RR | Old-away full RR | New peak | New common failures | New historical stronger failures |
|---|---:|---:|---:|---:|---:|
| w059-neutral-output-r048000 | 6.474423391e-06 | 0.0004413223771 | 3.285706043e-06 | 0/47 | 3/47 |
| w059-neutral-output-r096000 | 1.57375681e-05 | 0.000441376634 | 7.323920727e-06 | 0/47 | 8/47 |

The distinction between gates matters. W094 preregistered RR≤1e−4 **and peak≤1e−4** before scoring, following the campaign common gate. All94 seen stereo records pass that new discovery gate. Under W062's **original peak≤1e−6** gate, this new law still fails11/94 records (3 at48k,8 at96k), compared with old ties-away17/94. The original W062 rejection remains unchanged; this is not a claim that all original W062 guards now pass. Existing float/smoother residuals remain. All282 old-away projection records reproduce their historical scalars exactly. All4 W055 neutral prefixes pass their new common gates; active full-pair errors are retained as descriptive evidence, without revising W055's old verdict.

Engineering passes2212 Python/C++ quantizer checks and828000 bit-exact core/predictor frames. Raw128 calls,1/37/512-frame prefix partitions, fresh reset, finite/headroom, API0 and signal onset0 pass. These establish implementation fidelity only.

A second extension was frozen after cached support, with the same unchanged model: seven Output cases plus the default protections formed24 initial streams, followed conditionally by full248. Every strict/material/clipping gate passes:0strict losses,0material records,0clip-count increases. All nested **mean gates** pass within their original tolerances. Exact peak means can rise by tiny amounts; broad corpus change is negligible because those controls are mostly on the0.1dB grid. The meaningful improvement here is specific to off-grid Output controls; no general active-dynamics improvement is claimed.

FRESH-PROPOSAL.json fixes two root-only3second streams at48/96k, with12 new levels including six actual exact signed decimal ties, nearby biased controls,50 original full/all/settled windows, common gates, historical stronger diagnostics and continuous negative control. No worker vendor call or fresh capture occurred. Its metadata preflight passes. Root must independently review/freeze acquisition before using it.

The minimal E056 candidate.patch must never replace current main's full header. Production integration must quantize manual and virtual-bank target gains consistently while preserving raw host Output, processedOutput authority and the neutral guard's quantized target comparison. Fresh, current-main QuickMatch, actual387-parameter native, ARM, state/UI and hardware CPU acceptance remain outstanding. No production/shared-source/Git/device edits, audioFIFO, host-delay imitation, alignment, gain/time/phase fitting or saved candidate audio occurred.

Finalization setup correction: an initial nested-string Python writer failed to parse before creating any finalizer, report, summary or seal. The corrected standalone finalizer was then parsed/executed. Scientific source, model, outputs and decisions were unchanged.
