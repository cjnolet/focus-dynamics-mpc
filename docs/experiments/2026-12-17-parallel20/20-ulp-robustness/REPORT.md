# Fixed one-ULP robustness matrix

All 120 fixed streams completed. The prior history-clear model remains rejected; this engineering study does not promote it.

Each of four predeclared cases used nominal plus independent ±1 binary32 ULP requests for Speed, Priority, Priority frequency, Tilt, Output, Mix and Threshold, across every original segment. Both exact pinned libraries used fresh instances, full input, raw128 calls and original control boundaries. All neighbors, including DSP-clamped requests, remain in the ledger.

The matrix retains 5490 full/named/prefix records against each unchanged original nominal reference and each model’s own nominal anchor. Distinct perturbed requests have no new oracle output; their original-reference scores are descriptive. All four b95 nominal renders are bit-exact to the normative current-main arrays; the history-clear q2/case08 nominals also reproduce prior10 bit-exactly.

| Own-nominal sensitivity metric | History lower | Equal | History higher |
| --- | ---: | ---: | ---: |
| absolute_rms | 473 | 1915 | 174 |
| relative_rms | 502 | 1849 | 211 |
| peak_error | 164 | 2388 | 10 |

These are record/variant counts, with overlapping original windows retained. They are not independent trials. Every increase and decrease is retained in `SENSITIVITY-LEDGER.json`; no preferred request is selected.

| Case | Main max own-anchor peak | History max own-anchor peak | Main first480 max | History first480 max | Main first882 max | History first882 max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| speed-dev-soft-combined-r96000-q2p0 | 0.00165057182312 | 1.19209289551e-07 | 0 | 0 | 0 | 0 |
| new-reset08-strong-limiting-mix-output-r96000 | 2.86102294922e-06 | 2.86102294922e-06 | 3.57627868652e-07 | 3.57627868652e-07 | 5.96046447754e-07 | 6.25848770142e-07 |
| auto-active-soft-manual-r096000 | 1.98000001907 | 2.04890966415e-08 | 0 | 0 | 0 | 0 |
| guard-cold-soft-r044100 | 3.59490513802e-07 | 8.19563865662e-08 | 7.07805156708e-08 | 7.07805156708e-08 | 8.19563865662e-08 | 8.19563865662e-08 |

There are 3 case/variant requests with at least one out-of-range neighbor; these are explicitly labeled DSP clamping in `REQUESTS.json`. Threshold additionally retains its existing 0.1 dB quantization. Zero requests and their signed subnormal neighbors are preserved.

API latency remained zero (540 readings). Source-defined audio latency remains zero, no FIFO was added, and measured full-stream stereo/SIDE onsets at exact nonzero and 1e-12 thresholds match the original input. These onset checks do not measure attack/release or filter group delay.

The old nominal case08 first480 material regression and clipping-count veto remain unwaived. `NOMINAL-DIAGNOSTICS.json` retains the four-case nominal strict/material/clipping recheck, including both fixed prefixes. Neither the 224-case suite nor fresh sonic acceptance was performed.

Exact request order/data/source/library/metric pins were sealed in `PLAN-FREEZE.json` before any audio output. Source archives and all 120 arrays remain local. `ROW-LEDGER.json`, `SPREADS.json` and `SCALAR-SUMMARY.json` retain every score, own-anchor difference, clipping count and min/max spread. `SAVED-ARRAY-SELF-CHECK.json` uses a separate metric/projection implementation over saved arrays; it is a same-agent audit.

No DSP edits, production checkout changes, reference loads, new audio captures, deployment, device changes, gain/time/phase fits, or best-value proposal occurred. No audible identity or vendor architecture is claimed.

Pinned library SHA-256:

- Current main: `b95a63a145d0fcbc8566ea1e4121d06e21177aaf1b6c10dc470dcbcbf209f2cd`
- Prior10 history-clear (still rejected): `49bce3a06f00aaa36ed38d30a90822a234b280398a6799f60ae23d1259d76ed2`

Plan SHA-256: `d98c4992f9b7ef803fd4b0b92f40da470efa34e3185397e5a9959372c6c8fb13`
Result SHA-256: `9951c67612564d6b54538df031ce44a152abd5ed865840d39d4dd9caf7782d84`
