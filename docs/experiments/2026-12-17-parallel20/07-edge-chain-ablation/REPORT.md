# NEW20 lane07: edge-chain ablation — both rejected (partial)

Two fixed global arms isolate the extra causal analysis stages tested together in prior10 lane04. **Bottom-only** adds one second identical existing BW6 analysis chain to band0; **top-only** adds it to band15. These are BW6 squared, not true Butterworth12 and not a vendor architecture claim. The two sources and libraries, data, identical witness order, target and gates were frozen together before either candidate produced output. No arm adapted to the other.

Exact baseline: main `14090be2`, old0.5.0 shelf geometry plus bounded Knee correction. Each private archive contains278 source files; only `include/focus/dynamics.hpp` differs. Existing detector scale, gain/curve/control/time laws, interior analysis, audio shelves/poles/root, wrapper/UI/version and zero audio FIFO remain unchanged.

| Arm | Exact candidate coverage | Strict losses | Material records | Increased unexpected-clip count | Result |
|---|---|---:|---:|---:|---|
| Bottom-only |1 full +105 original named =106 records |0 |8 |+69 on first full case |Rejected; target not evaluated |
| Top-only |5 full +432 original named =437 records, across5 complete streams and2 prefixes |0 |4 |0 |Rejected after warm4 target passed |

Bottom-only stops at the first prescribed stream, `auto-active-soft-manual-r096000`. Full ABS RMS rises `0.0490955439878 → 0.0504392199843`; RR rises `3.59303131195 → 3.69136752612`. Eight original named windows fail the material gate. Unexpected clipping rises **1356 →1425** at both the normative `.989999` and legacy`.99` thresholds. There are125 newly clipped locations; the count increase is69. These quantities are distinct.

Top-only passes the fixed primary target: four-Manual full-stream mean ABS RMS `0.0124827656039 → 0.0124410371163`, a decrease of`4.17284875607e-5` versus the required`1e-6`. It preserves all strict/material/clipping-count gates through these four streams, q2 full and the original case08 first480 samples. It then fails four original coldSoft44.1 first882 records. The passing target does not override that veto.

| Top-only completed stream/prefix | ABS RMS baseline → candidate | RR baseline → candidate | Peak baseline → candidate |
|---|---:|---:|---:|
| auto-active-soft-manual-r096000 | 0.0490955439878 → 0.0490954267078 | 3.59303131195 → 3.59302272888 | 1.00278172269 → 1.00278172269 |
| auto-active-hard-manual-r048000 | 0.000383572190841 → 0.000305678559735 | 0.0273262932327 → 0.0217770270049 | 0.0324135124683 → 0.026849463582 |
| auto-active-soft-manual-r048000 | 0.000372442319494 → 0.000297804695494 | 0.0271362617287 → 0.0216981415322 | 0.0297431200743 → 0.0246248841286 |
| auto-active-hard-manual-r096000 | 7.95039173033e-05 → 6.52385021703e-05 | 0.00568813399888 → 0.00466751016576 | 0.00831279158592 → 0.00698094069958 |
| speed-dev-soft-combined-r96000-q2p0 | 0.667474741408 → 0.667475042598 | 12.1433354926 → 12.1433409721 | 1.33259925246 → 1.33259925246 |
| new-reset08-strong-limiting-mix-output-r96000 (prefix480; only named windows scored) | 0.0320792737243 → 0.0320694129699 | 0.036800200075 → 0.0367888881688 | 0.273612357676 → 0.273779943585 |
| guard-cold-soft-r044100 (prefix882; only named windows scored) | 0.000675757033744 → 0.000907696087446 | 0.00908461645034 → 0.0122027154675 | 0.00212878733873 → 0.002794675529 |

All failed original records are retained below. Aliases are kept as distinct original records. Material limits are RR/peak increases at most`max(.001,.05*baseline)`, with only`1e-10` RR /`1e-8` peak numerical slack.

| Arm / original window | Quantity / bounds | RR baseline → candidate | Peak baseline → candidate | Failed quantity |
|---|---|---:|---:|---|
| bottom-only / active-all (`14`) | normalized_side / `[192000, 288000]` | 13.3253494213 → 15.3936209781 | 63.4090356678 → 63.4347021058 | relative_rms |
| bottom-only / active-nonzero-MID (`17`) | normalized_side / `[192000, 264000]` | 73.952867878 → 85.0675011788 | 63.4090356678 → 63.4347021058 | relative_rms |
| bottom-only / release-SIDE-only (`20`) | normalized_side / `[264000, 288000]` | 0.294363597936 → 1.48198315086 | 9.97906422615 → 30.7774423957 | relative_rms, peak_error |
| bottom-only / step1-MID0250 (`42`) | stereo / `[216000, 240000]` | 2.13621432644 → 5.10912722366 | 0.995840107091 → 0.996635448653 | relative_rms |
| bottom-only / step1-MID0250 (`43`) | mid / `[216000, 240000]` | 0.84626156185 → 5.01160169432 | 0.336556650233 → 0.996245128801 | relative_rms, peak_error |
| bottom-only / step2-MID00625 (`63`) | stereo / `[240000, 264000]` | 15.9086598447 → 17.5131243947 | 0.997102128342 → 0.997105557472 | relative_rms |
| bottom-only / step2-MID00625 (`65`) | normalized_side / `[240000, 264000]` | 5.68266981064 → 65.2982606062 | 22.1214755774 → 63.4347021058 | relative_rms, peak_error |
| bottom-only / step3-MID0 (`86`) | normalized_side / `[264000, 288000]` | 0.294363597936 → 1.48198315086 | 9.97906422615 → 30.7774423957 | relative_rms, peak_error |
| top-only / frame0-first20ms (`6`) | stereo / `[0, 882]` | 0.00908461645034 → 0.0122027154675 | 0.00212878733873 → 0.002794675529 | relative_rms |
| top-only / frame0-first20ms (`7`) | mid / `[0, 882]` | 0.00908465202788 → 0.0122035324985 | 0.00212521106005 → 0.00279109552503 | relative_rms |
| top-only / frame0-first20ms (`8`) | normalized_side / `[0, 882]` | 0.00901418162245 → 0.0104681303196 | 0.00978499650955 → 0.0122011303902 | relative_rms, peak_error |
| top-only / SIDEpulse-0-first20ms (`23`) | normalized_side / `[0, 882]` | 0.00901418162245 → 0.0104681303196 | 0.00978499650955 → 0.0122011303902 | relative_rms, peak_error |

Before any candidate output, every current-main saved baseline full/named scalar reproduced **exactly:224 cases /4483 records**. Only the normative current-main prediction manifest supplied baselines; historical inventory prediction fields were not used. Raw128 processing, original physical controls, event boundaries and original projection windows remain fixed, with no gain/time/phase fit, trimming or rescaling.

Both fixed impulse probes pass80 band/rate checks each,8192 samples per check, with maximum error0 under the prospective`1e-8` bound. Every unselected analysis path agrees with its existing single chain; the selected path agrees with an independently instantiated identical two-chain cascade. The selected edge response is intentionally changed. The unchanged audio/filter/control headers and source diff establish that the additional stage is in analysis only. Actual neutral whole-DSP impulses at8/44.1/48/96/192kHz begin at frame0, reproduce the input exactly and report0 latency. Completed development renders also report0 latency.

Bottom-only retains52 positive-delta records and4 zero-reference/undefined-RR records. Top-only retains36 positive-delta records and16 zero-reference/undefined-RR records. These flags and all original clipping remain in the scalar artifacts.

Bottom-only did not render the other three Manual streams or later witnesses. Top-only did not render the warm Threshold/Speed first-SIDE anchors, near-unity witness or remaining224 suite after the cold-start veto. Original193/192,195/194,199/198 and224/223 mean gates therefore remain **not evaluated**. No full224, fresh, format, sanitizer, hardware or audible-identity acceptance is claimed. No new plugin/reference loads, production edits, deployments, publication or parameter sweeps occurred.

Tooling: the first compile attempt could not find standard C++ headers. Its log is retained. Both arms then compiled with the charter-prescribed explicit SDK/include paths before the shared output freeze; no candidate outputs or model adaptation preceded the freeze.

Shared experiment freeze SHA-256: `964583317dbd85b1772077a78c32f1ce3b9f084d6e728032619e2b86df027bff`.

| Arm | Dynamics SHA-256 | Library SHA-256 |
|---|---|---|
| bottom-only | `b0fae8119ea2bcede233c8cd7fb538250a03dec90257d76d402facad94c8dc2a` | `e8050415452c80cb4ed2d125a1228233ecefd8cbbf0f98bfbaa6b0a4057dd17b` |
| top-only | `c0a9c659c9bb9eecccb6a3c1c276be8cf2340ef83b975dfcce28c67b5020420b` | `55c716e39420a57f5c5ae21fc428050318186abffadce070f791ee62388f82a0` |

Artifacts: `SUMMARY.json` is the two-arm scalar handoff; each arm has `candidate.patch`, `RUN.json`, `IMPULSE-PROBE.json` and saved private outputs. `OUTPUT-PINS.json` pins frozen source/data/helper/library/output evidence; `FINAL-PINS.json` adds the sealed report, scalar summary and execution logs. Raw arrays, libraries and private paths are local research evidence and must remain out of the public report package.
