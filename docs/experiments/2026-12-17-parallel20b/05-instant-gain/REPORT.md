# Instantaneous detector, gain-domain attack/release

Rejected on the complete fixed necessary panel: **8 full streams, 511 original named windows, and 2 additional correlated prefix windows (521 records)**. The manual-four mean-ABS target passes, but 10 baseline strict records are lost, 401 records materially regress, both cold guards add unexpected clipped channel samples, and both panel mean scopes worsen. No full224 run is eligible. All inputs/reference windows are previously seen development data; no new reference plugin was loaded.

This single candidate replaces the original amplitude envelope EMA with instantaneous `I=abs(analysis(mid))*detectorScale`, applies the unchanged Hard/Soft/bounded-Knee target law, and smooths only target gain: `G += (target-G)*(attackCoeff if target<G else releaseCoeff)`, with `G=1` on reset and float public band gains. The public energy getter reports instantaneous I. Existing time constants are unchanged. The prior NEW20B lane03 retained the amplitude EMA **and** a gain EMA; the prior cascade-envelope trial used two envelope stages. Neither is source-identical to this one-stage gain candidate. No coefficient sweep or alternate model was tested.

Source is an isolated selected archive of exact main `1d4bb919ea1718348757089239276a955eeb93b6`. Only `include/focus/dynamics.hpp` differs. Curve, threshold/Knee shaping, gain floor, roots, shelf realization/geometry, master gain, Mix and Bypass are unchanged. Production source, wrapper, IDs, state, version, index and hardware are untouched. This CAPI experiment does not claim a new native387-format validation.

| Full development stream | Baseline ABS RMS | Candidate ABS RMS |
| --- | ---: | ---: |
| auto-active-soft-manual-r096000 | 0.049095544 | 0.0176970898 |
| auto-active-hard-manual-r048000 | 0.000383572191 | 0.00569377918 |
| auto-active-soft-manual-r048000 | 0.000372442319 | 0.00599826268 |
| auto-active-hard-manual-r096000 | 7.95039173e-05 | 0.00577278167 |
| speed-dev-soft-combined-r96000-q2p0 | 0.667474741 | 0.00940817958 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.106638281 | 0.207148538 |
| guard-cold-soft-r044100 | 0.00105752559 | 0.758739232 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.000606220849 | 0.00955776669 |

The manual-four mean ABS falls `0.0124827656039 → 0.00879047831893` (decrease `0.00369228728494`, exceeding the frozen1e-6 target). Soft96 and q2 improve strongly, while the other three manual streams worsen. Their aggregate does not override the common gates.

All-eight mean ABS/RR/peak changes are `0.103213478875/1.99729643798/0.549620906706 → 0.12750195371/2.02736656693/0.561645337846`. Excluding q2, all three means also worsen. The original nested193/192,195/194,199/198,224/223 full-suite scopes were not evaluated because the necessary panel fails.

Unexpected clipping counts use `absY>=.989999 && absRef<.9`, per full stream: case08 `1273 → 10516`; guard44 `0 → 61428`. Legacy .99 counts are retained in `RUN.json`. Strict losses and every material/positive-delta record are retained there, including original zero-reference/undefined-RR flags, projections and bounds. The10 strict losses include correlated/aliased windows and do not represent10 independent trials. All511 original named windows are retained; the two added prefix windows below overlap their parent streams:

- `new-reset08-strong-limiting-mix-output-r96000` [0, 480]: RR 0.0368002001 → 0.015223697; peak 0.273612358 → 0.134547055.
- `guard-cold-soft-r044100` [0, 882]: RR 0.00908461645 → 0.0531311705; peak 0.00212878734 → 0.0102853477.

Engineering passes at44.1/48/96kHz: 3,009,600 independent per-sample target/recurrence comparisons have max error0 (both attack and release branches exercised); float gain transport matches; reset and empty calls preserve the declared states; the largest settled DC gain-target error is2.78777e-13 and constant-target error1.70197e-13, within the frozen1e-8 absolute static tolerance. Nine block comparisons are bit-exact across1/37/128/irregular calls and original step boundaries. Nine direct input-onset checks have zero delta, separate from analysis/detector timing; API audio latency is0 throughout all8 streams. No audio delay/FIFO was added.

The full source/library/helper/data pins and order/gates were sealed before outputs in `FREEZE.json`. Baseline full/named scalar fields were recomputed exactly from the authoritative current-main prediction mapping before candidate rendering. A final saved-array audit recomputes1,042 baseline/candidate scalar records exactly and verifies all frozen pins. `SCALAR-SUMMARY.json`, `RUN.json`, `ENGINEERING.json`, `SOURCE.patch`, `SOURCE-MANIFEST.json` and `OUTPUT-PINS-FINAL.json` carry the result. Dense audio, binaries and raw local paths remain private. No source acceptance, fresh validation, listening/ABX result or audible identity is established.
