# Exact actual-root compensation for DC-normalized stages

**Rejected after all eight fixed streams.** The candidate repairs the earlier DC-normalization trial's static mismatch but worsens the largest dynamic errors. All original failures remain visible; no source promotion qualifies.

This is a private source-only archive of exact main `6212b59bd669743029914eb69af36bc1afd84c98`. Only `include/focus/live_shelf.hpp` and `include/focus/dynamics.hpp` differ. Each second-order shelf keeps the original coefficients, poles, zeros and physical DF1 input/output histories, then multiplies its numerator by `r²`, where `r` is the **unchanged production float sixth root** promoted to double. Main's exact-unity wire branch and history updates remain. The bank accumulates `P=product_edge((double(r)*double(r))³)` and multiplies the final wet output by `G15/P`. It does not replace the final gain by G0 or substitute exact roots.

For fixed coefficients, each normalized section is `Htilde=r²H`; three sections give `r⁶H_edge`. Therefore `G15/P * product(r⁶H_edge)=G15*product(H_edge)` in exact arithmetic, without assuming the approximate roots telescope. The prior rejected DC-unity study used G0 and removed the wire branch; its root-product defect and rejection remain unchanged. This is one different, prospectively frozen candidate. Gain placement changes the physical histories under modulation, so fixed equivalence is not a proof of identical dynamic response or stability.

All16,416 fixed fullbank transfer checks pass across four rates, eight unchanged gain patterns and513 DC-to-Nyquist frequencies per combination. The bound is `1e−8+1e−8*abs(reference complex transfer)`; maximum absolute difference is7.27256033173e-11. All480 time-domain section/cascade checks also pass normally and under ASan+UBSan, with maximum error3.42790240637e-10 against `1e−8+1e−8*referencePeak`. They use the known fixed ratio⁻² or ratio⁻⁶ compensation, never a fitted gain. Finite output, exact reset repetition and equal causal onset pass. The freeze explicitly permitted the complete small diagnostic panel even if a numerical preflight failed; no such waiver was needed.

Every b95 baseline rerender is uint32 exact to the normative current-main prediction mapping and reproduces its original saved scalars before candidate audio. The complete8 full +511 original named records are retained, plus two prefix aliases. Fresh instances, raw128 calls, original controls/boundaries/projections and every clipped sample remain unchanged; there is no alignment, priming, resampling, gain/time/phase fit or audio FIFO.

| Full stream | Main ABS | DC-normalized ABS | Unexpected clipping count |
| --- | ---: | ---: | ---: |
| speed-dev-soft-combined-r96000-q2p0 | 0.66747474141 | 0.74730183825 | 101302→127824 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.10663828074 | 0.11590413411 | 1273→1422 |
| guard-cold-soft-r044100 | 0.0010575255903 | 0.0010580847692 | 0→0 |
| auto-active-soft-manual-r096000 | 0.049095543988 | 0.11305271312 | 1356→7198 |
| auto-active-hard-manual-r048000 | 0.00038357219084 | 0.00039290024544 | 0→0 |
| auto-active-soft-manual-r048000 | 0.00037244231949 | 0.0065412340214 | 0→2 |
| auto-active-hard-manual-r096000 | 7.9503917303e-05 | 8.8382333145e-05 | 0→0 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.00060622084917 | 0.00060245833784 | 0→0 |

The q2 improvement target fails: its absolute RMS error grows instead of falling by90%. There are0 original strict losses,196 original material records and4 cases with increased unexpected clipping counts. The two retained threshold conventions and overlapping named/prefix aliases are reported separately in `RUN.json`; they are not independent physical failures. The remaining216 streams and all required full224 nested means are unevaluated. Panel means are retained and do not override individual failures.

All8 raw37/raw128 comparisons pass bit exactly. Input-relative first-nonzero channel onsets and API latency remain zero in these tested streams; filter/detector timing is separate. Independent original-index saved-array rescoring verifies1042 metric records across both models and prefix aliases with maximum scalar delta0, including all zero-reference/undefined-RR flags and clipping counts. Source parity confirms all archived paths except the two stated headers unchanged.

MPC387 ordered IDs,15 persistent controls,4 programs,UIDFQsg,statev2/8944bytes,FreqHeads,version,UI and wrappers are preserved by source comparison only. Native/ARM/state/UI runtime and CPU were not tested. No Waves load, new capture, device/install/restart, production source/index, Git branch or remote changed. All data are previously seen development evidence; no audible identity, vendor architecture or fresh acceptance is established.

`PLAN-FREEZE.json` precedes all candidate test outputs and pins the source, libraries, complete cached data, order, gates and runner. `BUILD.json`, `FULLBANK-TRANSFER.json`, `ENGINEERING-SUMMARY.json`, `RUN.json`, `SUMMARY.json`, `candidate.patch`, source and saved-array audits retain evidence. A pre-output printed-bound field correction is performed literally by `prepare.py`; it changes no model or test threshold. Raw media/arrays, libraries and source archive remain private. Final pins are sealed only after all experiment/log writers close.
