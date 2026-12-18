# Bounded Knee correction experiments E096–E100

All five fixed models are **rejected**. No production source, Git, device or installed plugin changed.

These are five new bounded correction functions. They retain the exact shipped1/16 correction factor and replace its reciprocalGain term with harmonic, equal-power, detector-softmax, cubic-Hermite or half-cosine alternatives. The complete maps tested in E081–E085 remain rejected and are not recounted. No weight, coefficient or tau sweep occurred. All five plans, sources, libraries and gates froze before outputs.

| Experiment | Bounded alternate | Full/named coverage | Main strict losses | Original material records | Clipping convention records |
|---|---|---:|---:|---:|---:|
| E096 | Bounded harmonic correction | 14/745 | 0 | 70 | 0 |
| E097 | Bounded equal-power correction | 14/745 | 0 | 60 | 0 |
| E098 | Bounded detector-softmax correction | 224/4259 | 3 | 57 | 2 |
| E099 | Bounded cubic-Hermite correction | 14/745 | 0 | 54 | 0 |
| E100 | Bounded half-cosine correction | 14/745 | 0 | 51 | 0 |

E098 bounded detector-softmax passes the fixed14-case panel and therefore receives the predeclared224-case extension. It still loses three strict records that overlap one physical final Hard-transition interval in `soft-neutral-nyquist-a0500-r48000`. On the full final segment[912000,960000), RR rises from0.0000336054 to0.000172680 and peak from0.00000308082 to0.0000192681. The overlapping post5ms and post200ms records are retained as aliases, not three independent faults.

E098 also increases unexpected clipping4292→4298 in `fresh-knee09-limiting-mixed-guard-r96000`. The two retained clipping thresholds produce two convention records for that one physical case. Its all224 mean RR is0.103089014381 versus E0560.103021344426; ABS0.008455856079 versus0.008451671170; peak0.098401471581 versus0.098286585586. It improves substantially over main because it inherits E056, but the alternate correction slightly worsens E056 and fails source gates.

The bounded E096/E097/E099/E100 functions finish all14 fixed streams, with70/60/54/51 original material records respectively and no strict or clipping-count loss in that panel. None qualifies for224. Their full-map counterparts and all saved common-case comparisons remain in RUN; attenuation reduces some full-map failures but does not rescue the hypotheses. The comparison is not assumed monotonic: bounded equal-power has60 material records versus44 for its earlier full map.

All five retain E056's q2 unexpected clipping removal and cold480 behavior. Both11-second no-Quick-Match traces per model retain future/recent wet-power ratios1.00510496559 and0.999607718571; the first main trace had47.151843×. These shared gains do not validate the new Knee corrections.

Each model passes1,232 curve-domain rows,224 exact endpoint-bit comparisons and a separate70-digit Decimal evaluation of the bounded equation. Normal and ASan/UBSan builds pass72 core block comparisons,72 resets and24 onset checks at44.1/48/96/192kHz. All70 raw37-versus128 panel renders are bit-exact. The source retains the existing Knee pole and all detector/profile/Threshold/output laws, exact E056 shelf and387-parameter UI/state source. API latency remains0; there is no added audio FIFO or intentional delay.

A separate same-worker saved-array implementation rescored30,116 metrics and120,464 exact flags from1,120 array checks, including all available saved full17 counterparts. It passes its recorded mixed tolerance with maximum scalar delta7.96944732429e-11. This is a different implementation, not an independent worker review.

Total coverage is280 primary full streams,7,239 original named records,10 physical prefix aliases(20 main/E056 comparison records),10 no-Quick-Match streams and70 block-partition rerenders. All original windows, positive deltas, clipping conventions and zero/undefined flags remain. No scientific or reporting correction/fallback occurred.

No new Waves loads, fresh acceptance, actual native/ARM integration, CPU acceptance, hardware operation or listening occurred. E056 engineering is reused with attribution. Raw arrays, observer bins, reference/input media and binaries stay private; only sanitized scalar reports and own source patches are suitable for publication.

See DERIVATION.md, PLAN-FREEZE.json, each experiment's MODEL/PLAN/RUN and patches, SAVED-ARRAY-AUDIT.json, SUMMARY.json and FINAL-PINS.json.
