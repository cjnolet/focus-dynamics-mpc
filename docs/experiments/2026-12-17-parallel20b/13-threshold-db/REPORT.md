# Threshold smoothing in dB: rejected

One fixed current-main `1d4bb919` model replaced the independent linear-amplitude Threshold smoothers with one persistent double dB state, reset to zero. After existing Threshold quantization, each sample updates `T += (double(p.threshold) - T) * controlSmoothing`; the unchanged amplitude lookup receives `float(-T)` and `float(T)` for drive and floor amplitude. The existing 20 ms coefficient, floor power8, makeup, Knee, Priority/Tilt, detector, root, shelves, output, Mix and wrapper remain unchanged. This differs from prior Priority/Tilt AMP20/DB20 curve trials and Drive0 models.

The complete predeclared panel covered **23 full streams +682 original named windows**, plus the two explicit first480/first882 guards (**707 scored records**). All15 full streams in the union of families `threshold_step_first_side` and `threshold` are included, followed by all8 common witnesses. Every original projected window, control boundary and embedded preroll was retained. Correlated and aliased windows remain in scoring; they are not independent evidence. These are cached, previously seen development data; no reference loads or captures occurred.

The target required Threshold-family full-case mean ABS at least1e-7 below baseline. It instead worsens from **0.00231058071658569 to 0.00751520467206619** (increase 0.0052046239554805). Mean RR rises 0.0207536887365776→0.0676412099371579, and mean peak error rises 0.0175864759832621→0.081092709582299.

- **7 strict losses** and **162 material records** fail the unchanged full/named/prefix gates.
- Unexpected clipping channel-sample counts increase for q2 **101302→101316** and case08 **1273→1328** at the normative0.989999 threshold with abs(reference)<0.9. Legacy0.99 counts are retained in RUN.json.
- Panel mean ABS/RR/peak worsen both with and without q2. All arrays are finite and all actual latency readbacks are zero.

For example, `first-side-step-offset0085-a0250-r48000`, first-SIDE window[24085,24086], loses strict status: RR6.092947192605886e-6→0.0021832463425740445 and peak6.079673767089844e-6→0.002178490161895752. This one-sample normalized SIDE window is correlated with the full stream; it is preserved as an original acceptance record.

The engineering checks pass: **45000** direct quantized dB recurrence steps (maximum absolute deviation0), **30** equilibrated-control baseline/candidate static audio checks (maximum absolute and relative difference0 against the frozen1e-8 absolute bound), **15** irregular-block and **15** reset comparisons (bit-exact), and **15** measured impulse-onset/reported-latency checks (all0). Rates are8,44.1,48,96,192kHz. Static equivalence covers equilibrated controls; it does not excuse the measured transient failures.

Baseline scalar recomputation was exact for all23 streams and682 original named records before any candidate stream render. Candidate processing used fresh cores and raw128 calls shortened only at original control boundaries; there was no time, gain, phase, alignment or sample selection fit. Source and data pins were checked before and after execution.

**No full224 replay was run:** the complete necessary panel fails its frozen target and common gates. Therefore nested193/192,195/194,199/198,224/223 candidate means are untested. No production source, UI/version, device, reference host, deployment or publication changed. This rejected development study establishes no sonic or audible identity.

The two preparation exceptions occurred before candidate outputs and are retained in PREPARATION-FAILURES.txt: an optional family metadata lookup and a post-freeze diagnostic print. The exact fixed source/model/data/gates were unchanged. See SUMMARY.json for every failed gate, all162 material records and all positive-delta records; RUN.json retains complete scalar window results, original bounds/projections, zero-energy/undefined-RR flags, latency readbacks and local saved-output hashes. SOURCE-MANIFEST.json and candidate.patch identify the sole source change. FINAL-PINS.json is sealed after all writers exit and excludes only its own self-referential hash.
