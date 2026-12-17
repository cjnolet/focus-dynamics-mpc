# Reverse whole audio shelf cascade

Rejected. The one fixed candidate reverses the existing fifteen audio shelves from ascending to descending crossover frequency. Q2 absolute RMS error improves only 1.586107%, failing the frozen ≥90% target, with 98,164 unexpected clipped channel samples remaining. Case08 adds 119 unexpected clipped samples and material error regressions.

The complete predeclared COMMON8 panel ran: 8 full streams plus 511 original named records (519 canonical records), plus the two declared prefix checks. There are 0 strict losses, 36 material records (1 full, 35 named), and 177 canonical records with at least one positive error delta. All 60 baseline strict named passes remain. The 36 material records comprise 10 case08 records and 26 Manual Soft96 records. Soft96 improves as a full stream while failing those local windows; the full result does not erase them.

| Fixed witness | Absolute RMS baseline → candidate | Relative RMS baseline → candidate | Unexpected clips baseline → candidate | Material records |
| --- | --- | --- | --- | --- |
| q2 Soft96 | 0.6674747414 → 0.6568878758 | 12.14333549 → 11.95072916 | 101302 → 98164 | 0 |
| case08 | 0.1066382807 → 0.1120277675 | 0.1571301076 → 0.1650714455 | 1273 → 1392 | 10 |
| cold Soft44.1 | 0.00105752559 → 0.001057193127 | 0.01824411364 → 0.0182383781 | 0 → 0 | 0 |
| Manual Soft96 | 0.04909554399 → 0.03922722366 | 3.593031312 → 2.87082353 | 1356 → 675 | 26 |
| Manual Hard48 | 0.0003835721908 → 0.0003835721908 | 0.02732629323 → 0.02732629323 | 0 → 0 | 0 |
| Manual Soft48 | 0.0003724423195 → 0.0003724409456 | 0.02713626173 → 0.02713616163 | 0 → 0 | 0 |
| Manual Hard96 | 7.95039173e-05 → 7.95039173e-05 | 0.005688133999 → 0.005688133999 | 0 → 0 | 0 |
| near-unity Priority48 | 0.0006062208492 → 0.0006066586044 | 0.0064797892 → 0.006484468289 | 0 → 0 | 0 |

The clipping definition is abs(candidate) ≥ .989999 with abs(reference) < .9, counted per full stream; the historical .99 count is also retained. Case08 increases from 1,273 to 1,392. Q2 falls from 101,302 to 98,164 and fails the required zero count. No samples or correlated windows were removed.

Case08 first480 is RR .0368002000750 → .0374134321247, peak .273612357676 → .278819561005; both remain inside their material allowances. Cold Soft44.1 first882 is RR .00908461645034 → .00909314684298, peak .00212878733873 → .00213024765253; it also remains inside its allowances. These prefix checks do not override the other failures. SUMMARY.json records 20 identical projection alias groups; overlapping/aliased windows remain separate, using their original bounds and projections. All 16 zero-reference-energy records retain the undefined-unfloored-RR flag and original floored scalar convention.

The source is a private archive of exact main `1d4bb919ea1718348757089239276a955eeb93b6`. Only the shelf-loop direction and its comment differ. The candidate visits edge14 through edge0; each original shelf keeps its three SOS order, coefficient/root ratios, DF1/unit history semantics and original bandgain indexing. Detector, gain/curve laws, high-band scalar after the cascade, output/Mix and zero-latency route are unchanged. No model fit, smoothing, delay, input selection or alternate candidate was added.

For constant coefficients, each scalar shelf is LTI and the same rational transfer factors commute. This does not imply that modulated filters commute: each shelf receives a different history when its upstream shelves change. The fixed transfer check passes the prospective `absError <= 1e-8 + 1e-8*referencePeak` bound across 4 rates × 5 gain shapes × 513 bins: maximum absolute difference 7.7765159457e-16, maximum normalized difference 7.7765159457e-16. The corresponding impulse/deterministic-sequence maximum absolute difference is 2.76525330412e-13, normalized 1.12183307886e-11.

Engineering passes: unity/cycle/reset checks, 12 bit-exact variable-block comparisons, 4 bit-exact whole-core reset comparisons and 16 channel-onset checks at44.1/48/96/192kHz. Active and neutral antiphase impulse onset is frame0 and reported latency is0. Before any candidate execution, all8 private baseline renders reproduced the authoritative b95 arrays bit-exactly and every recomputed full/named baseline scalar matched exactly. Source/library/data/helper pins were frozen before output and reverified afterward.

The complete224 replay and its nested193/192,195/194,199/198,224/223 means were not run because the necessary panel fails. Panel averages are descriptive only. All data are previously seen development evidence. There were zero reference-plugin loads, other-new-lane outcome reads, retunes, production/UI/native-wrapper edits, hardware actions or deployments. This result establishes neither audible identity nor a vendor architecture.

Artifacts: PLAN-FREEZE.json, reverse-cascade.patch, SOURCE-MANIFEST.json, BUILD.json, BASELINE-PARITY.json, ENGINEERING.json, RUN.json, PANEL-SUMMARY.json and SUMMARY.json. Dense arrays, binaries and reference material remain local. OUTPUT-PINS.json is sealed after all experiment log writers exit.
