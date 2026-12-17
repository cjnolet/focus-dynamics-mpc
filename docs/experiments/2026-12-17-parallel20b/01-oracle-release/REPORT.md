> Publication clarification: the detector-entry sentence below was corrected to distinguish measured input cancellation from unknown vendor internals. The original private report remains pinned.

# Fixed MID-off / first-SIDE release probes

**Complete mechanism-research panel; current b95 does not reproduce the fixed reference responses.** All 56 new reference streams and 56 b95 renders completed. Only **1/56** fixed first-64-ms normalized SIDE responses and **2/56** first taps meet the predeclared error gates. No source, UI, version, plugin installation or device changed. No candidate promotion or vendor-envelope identification is claimed.

## Validation before new captures

The unchanged, previously validated headless JUCE capture host (`4efa53c93934…`, source `b103f271ae92…`) loaded only **IDX LIVE Intelligent Dynamics Stereo**, installed external version **15.5.79.262**, from the exact previously pinned WaveShell. All ten installed bundle/component metadata and executable pins matched the previous validated captures.

Five complete original streams were replayed before the new grid: fresh-reset Soft bursts at 44.1/48/96 kHz and warm Threshold steps at Speed 10/40 at 48 kHz. Every float32 output matched its original cached reference **uint32 bit for bit**, including signed zero. Original inputs, controls, event bounds, public parameter readbacks and all raw frames were retained. Every defined L/R/MID/SIDE input-relative onset matched the original cache with **zero signal-frame offset**. Every original before/after/final API latency was zero. [Validation freeze](VALIDATION-FREEZE.json) and [full validation result](validation/RUN.json) retain exact pins and original provenance.

The host uses public exact normalized setters, independent public exact-numeric parser and inverse/readback checks; a fresh instance per audio stream; `prepareToPlay` and raw 128-frame callbacks, shortening only at original control bounds/final length; no editor, audio device, callback reset, added pre-roll, PDC, trim, resampling, time/gain/phase fit or output shift. Parameter-only preflight uses separate fresh **no-audio** instances. Total actual audio: **5 validation replays + 56 new streams = 61**; 61 separate no-audio preflight instances. Discovery enumerates the WaveShell but no other plugin component is instantiated for audio.

## Frozen mechanism panel

The single grid was frozen only after validation: 48/96 kHz × Hard/Soft × Speed 10/40 × first-ever SIDE impulse at offset 0/1/8/32/128/512/2048 samples after MID stops at exactly 2 seconds. Threshold −24 dB; Manual gain; Output 0 dB; Mix 100%; Priority Off; Tilt 0. MID is a 1 kHz sine of peak amplitude .25 for exactly `2*rate` frames, then exact float32 zero. SIDE is exactly `1/128` for one sample and zero otherwise. `L=MID+SIDE`, `R=MID−SIDE`. The [grid freeze](GRID-FREEZE.json) specifies the exact float32 generator, all 112 input-file pins, fixed order, controls, windows and gates before any new capture. Every stream retains at least 64 ms after the latest SIDE offset.

Input MID `(L+R)/2` is **exactly zero throughout the SIDE event and after MID-off**; SIDE is exactly zero before its first-ever impulse and after that single sample. Those properties were checked on every stored input before capture and again during scoring. The same immutable current-main `b95a63a145d0…` CAPI processes each identical input with a fresh instance and the unchanged nominal physical requests. Vendor normalized readback rounding is retained in `RUN-v2.json`; the core requests were not fitted to it.

The fixed observable is `h[k] = (L_out[pulse+k] − R_out[pulse+k]) / (2*(1/128))` at original frame indices. Windows are the first tap, first 3, first 512, first 64 ms and the full original postpulse tail. Seven fixed energy bins and all complete stereo arrays are retained. There is no fitted alignment or gain. The falsification gate asks whether b95 matches **every** first-64-ms SIDE response with both relative RMS and normalized peak error ≤1e-4; a separate first-tap gate requires absolute h0 error ≤1e-4. These are mechanism diagnostics, not heldout candidate acceptance.

## Results

All 56 mechanism guards pass: finite full-length reference output; SIDE before the pulse exactly zero; no reference peak ≥.9; exact input MID zero at SIDE; all reported reference/core API latency zero; all defined direct raw-frame signal onsets zero for reference and b95. Maximum complete-stream peak is 0.250225514 for reference and 0.250063896 for b95. There are zero unexpected b95 clipped samples under both retained .989999 and legacy .99 definitions.

Across all 56 fixed first-64-ms responses, b95 relative RMS error ranges **2.5477976e-06 to 0.049760291**, and normalized peak error ranges **1.7651502e-06 to 0.019234926**. The only complete-response match is `release-r048000-hard-s10-d2048`. The h0-only matches are `release-r048000-hard-s10-d2048`, `release-r048000-hard-s40-d0128`. Every other case remains a failed fixed match; none was dropped.

The table lists h0 in the frozen offset order **0, 1, 8, 32, 128, 512, 2048 samples**. All values are direct observations, without a fitted release curve.

| kHz | Knee | Speed ms | Reference h0 sequence | b95 h0 sequence |
| --- | --- | --- | --- | --- |
| 48 | Hard | 10 | 0.97132355, 0.97132599, 0.97119856, 0.97119856, 0.97119200, 0.97788921, 0.99999824 | 0.97088218, 0.97087729, 0.97093582, 0.97093442, 0.97233209, 0.98773506, 1.00000000 |
| 48 | Hard | 40 | 0.97125292, 0.97125411, 0.97122145, 0.97122210, 0.97122049, 0.97293878, 0.98915145 | 0.97091794, 0.97091663, 0.97093105, 0.97093093, 0.97128463, 0.97536483, 0.99134701 |
| 48 | Soft | 10 | 0.95309166, 0.95309293, 0.95299435, 0.95265931, 0.95103058, 0.95511511, 0.98742041 | 0.94975215, 0.94974053, 0.94939661, 0.94843662, 0.94871289, 0.96044233, 0.98980033 |
| 48 | Soft | 40 | 0.95303862, 0.95303762, 0.95301342, 0.95292848, 0.95248541, 0.95333365, 0.96496069 | 0.94977574, 0.94977272, 0.94968605, 0.94943780, 0.94946277, 0.95252129, 0.96476310 |
| 96 | Hard | 10 | 0.98549807, 0.98549986, 0.98548484, 0.98541522, 0.98541467, 0.98526448, 0.99821901 | 0.98525065, 0.98524892, 0.98524952, 0.98529172, 0.98527652, 0.98847410, 1.00000000 |
| 96 | Hard | 40 | 0.98546308, 0.98546374, 0.98545933, 0.98544204, 0.98544198, 0.98540279, 0.98916286 | 0.98526824, 0.98526764, 0.98526812, 0.98527849, 0.98527455, 0.98609564, 0.99036074 |
| 96 | Soft | 10 | 0.97615674, 0.97615844, 0.97612381, 0.97581530, 0.97533147, 0.97422376, 0.98434949 | 0.97442105, 0.97439790, 0.97422552, 0.97395134, 0.97329096, 0.97563204, 0.98679841 |
| 96 | Soft | 40 | 0.97612928, 0.97613049, 0.97612095, 0.97604251, 0.97591303, 0.97556418, 0.97827193 | 0.97443242, 0.97442651, 0.97438335, 0.97431302, 0.97413406, 0.97469464, 0.97805801 |

Reference h0 changes from offset0 to2048 by .00214–.03433 across the eight fixed rate/Knee/Speed groups; b95 changes by .00363–.04005. Early reference h0 can dip after MID-off before increasing. `SUMMARY.json` retains every prespecified offset/Speed/Knee contrast, and `RUN-v2.json` retains every tail-energy bin, warm-MID/output-tail measurement and complete per-case scalar score. These observations falsify b95's exact fixed-response reproduction under the frozen test, while showing that a naive first-tap recovery reading cannot by itself isolate a release envelope.

## Timing and interpretation limits

API latency and original-frame signal onset are measured separately and are zero here. This headless synchronous host has **no audio device**, so device/callback-arrival latency is unmeasured; 128-frame callback chunking is not an inserted 128-sample signal delay. No signal samples were shifted.

Input MID is zero at the SIDE impulse, but MID output, filter and detector tails can persist. The first-ever SIDE impulse removes previous SIDE-state history; it does not remove shared detector history. The impulse cancels from current FOCUS’s MID detector; its effect on unknown vendor internal paths is not established. With one fixed amplitude and no separate no-pulse control stream, this panel cannot establish exact infinitesimal linearity. Knee, band interactions, filter realization, coefficient/gain smoothing and detector state remain possible contributors. No unique vendor envelope law, exponential time constant or internal location is inferred. New inputs or a parameter/tau sweep were not selected after seeing outcomes. These 56 references are now seen mechanism/development evidence, never fresh candidate acceptance or audible-identity evidence.

## Preserved reporting failure and continuation

The original `run_grid.py` completed the reference phase (host exit0, 56/56) and rendered the first b95 case, then `json.dumps` rejected a NumPy boolean in the scalar row. Its exception handler encountered the same serialization issue. Original source/logs and the last valid pre-score checkpoint remain unchanged in `RUN.json` and `RUN-initial-reporting-failure.json`. No capture failed and no recapture occurred.

[Reporting correction freeze](REPORTING-CORRECTION-FREEZE.json) sealed all already-complete raw reference files before continuation. The cached-only continuation adds NumPy-scalar JSON conversion and removes the reference subprocess entirely; equations, inputs, windows and gates remain unchanged. A pre-execution stdout-only formatting adjustment is also pinned in `REPORTING-EXECUTION-FREEZE.json`; its earlier source is retained. **[RUN-v2.json](RUN-v2.json) is the authoritative completed score**, with [SUMMARY.json](SUMMARY.json) as its scalar summary. An independent direct-sample/sum-squares crosscheck reproduces every h0, peak, gate and zero-SIDE-prefix result for all56, with RR discrepancy ≤1e-12, in [SCALAR-CROSSCHECK.json](SCALAR-CROSSCHECK.json).

[Source manifest](SOURCE-MANIFEST.json) and empty `source.diff` preserve exact main `1d4bb919ea17…`; the source checkout remains clean and its current headers and b95 library pins unchanged. All raw captures, dense arrays, binaries and private absolute-path metadata stay local. Public sharing should use only a sanitized scalar/report package. No additional reference loads are needed or authorized by this report.
