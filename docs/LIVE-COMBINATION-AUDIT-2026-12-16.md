# FOCUS Dynamics / IDX LIVE development audit — 2026-12-16

FOCUS remains at **0.5.1**. This iteration produced useful measurements but no DSP correction that passed the existing regression requirements. Full sonic identity with IDX LIVE remains unachieved. No 0.5.2 release, updated installation or candidate promotion occurred.

We captured 42 new development streams: 16 Priority/Tilt factorial cases and 26 Speed cases. All 84 before/after host latency metadata readings were zero. No new fixed signal-delay measurement was performed. Original controls and sample frames were retained, with no per-case timing, phase or output-gain fit.

Two candidate families were checked against 163 observed development cases and 2,143 named windows. The exact-gain identity guard retained all 20 existing full-stream strict passes and 435 window passes, but introduced four material regression records in two cold-onset cases. Its combined mean errors improved, while the 121-case mean peak error and both 120-case secondary means worsened. The three-constant Tilt profile retained those passes too, but failed 81 material records across 16 cases and worsened both complete-cache means. The individual regression limits apply even when an aggregate improves.

A separate residual-state version of the identity guard fixed the 96 kHz Nyquist regression, but still failed the old Priority-shape case: full-stream relative RMS error rose from 0.000248 to 0.215028. It was rejected after 22 cases and 511 windows, before the complete cache or any fresh acceptance work.

The Speed experiment found exact reference-to-reference integer-anchor equivalence in all 26 captured streams. Both corresponding FOCUS candidates nevertheless increased waveform residuals substantially. Independent Priority/Tilt normalization contradicted the measured Lo-Shelf interaction. A close Tilt endpoint fit did not identify the interior behavior and failed the wider cache. Offline checks of four historical 0.5.0 gain/pole smoothers also contradicted the measured first-SIDE onset behavior; that result applies to those specific frozen variants.

No new acceptance screening, fixtures, plan or reference queries were started for the rejected follow-up candidates. The accepted DSP headers, C API core, native binary, signed VST3 executable and distribution ZIPs remain byte-for-byte unchanged. Reference audio and dense measurements stay in local ignored research directories.

The [scalar audit](measurements/2026-12-16-live-combination-audit.json) retains the exact counts, every full-stream aggregate scope, individual regression records, limitations and evidence hashes. These residual measurements do not express a percentage of perceptual similarity. Quick Match continues to mean adjusting Output for level-matched A/B; this audit does not establish its parity or equate it with Auto Gain.
