# W031: fixed 65-node Quick Match bank at clipping boundaries

**The one frozen 65-node variant passes the new recent-level objective and every declared regression/engineering gate. It remains unaccepted and unpromoted.** All 16 new constant-DC programs pass the exact past-300-ms first/third ±0.1 dB requirement. Six programs failed that requirement with unchanged W026's 33 nodes; all twelve failed first/third checks are corrected. All eight original strong-clipping programs also pass the recent objective. The original W026 future-window rejection remains: the 65-node variant still misses five future checks in the same two 96 kHz burst programs, including four first/third checks. A separate root-owned functional acceptance phase must judge the recent objective; this experiment waives no earlier gate.

PLAN-FREEZE.json SHA256 `61a6b9491f2731632427920d56c274c6e1556ea778c0a20be40ceded912af87c` was sealed before any W031 synthetic or DSP outputs. The exact model differs from W026 only in six dimensional/grid substitutions: 65 nodes, denominator 64, and last lower interval 63. Its moments, 300 ms EMA, 20 ms gain smoother, float makeup/target arithmetic, clipping-loss cutoff, analytic quadratic, signbit rule, bracket selection, linear-manual-gain interpolation, legal endpoints, and audio arithmetic are unchanged. Seven other headers are byte-identical. There was one new model and no tuning or alternative after outputs.

An additive pre-output prose correction retains the original plan and corrects its inherited selection sentence from W026's 32/31 interval to 64/63, already specified correctly in the frozen grid equation and source. Source, runner, numerical rules and gates were unchanged. The later independent scalar audit has a separate metadata clarification: it hashes encoded input-file bytes for pin checks but never decodes or renders audio.

The prospective physical witness is reproduced. At 48 kHz, MID DC 0.90, Hard Threshold −1.6, Manual, Mix 100, Speed 10, the unchanged analytic gain is 1.09235100747 (manual Output 0.76724427128 dB). The 33-node analytic cell spans 0.375–2.0625 dB; its high-node clipping-loss EMA is 0.1113669533. W026 therefore chooses a clipped-bank interpolation of 0.90147197247 dB and misses the recent level by +0.13422779852 dB. The 65-node cell spans 0.375–1.21875 dB; its high-node loss is 6.9474670e−10, below the unchanged cutoff. It retains the analytic result, storing 0.76724427938 dB. This is evaluation of the frozen analytic rule, without a fitted gain or searched solution.

The new panel is exactly 48/96 kHz × DC 0.88/0.90/0.92/0.94 × Threshold −1.6/−2.4, with Hard/Manual/Mix 100/Speed 10/initial Output +18. Both fixed models run on all 16 programs, with clicks at 5/7/9 seconds and original future windows [6,7), [8,9), [10,11). Every input and clipped output sample is retained in each metric.

| New DC16 metric | W026 33 nodes | W031 65 nodes |
| --- | ---: | ---: |
| First recent ±0.1 dB passes | 10/16 | 16/16 |
| Third recent ±0.1 dB passes | 10/16 | 16/16 |
| First maximum absolute recent error | 0.278029013 dB | 0.000000600 dB |
| Third maximum absolute recent error | 0.278029006 dB | 0.000000588 dB |
| First mean absolute recent error | 0.085361190 dB | 0.000000363 dB |
| Third mean absolute recent error | 0.085361177 dB | 0.000000353 dB |

The same six DC programs fail all three W026 future windows and pass all three W031 windows. No DC future window clips. These stationary witnesses do not establish a future guarantee on varying content.

After the DC gate passed, the unchanged eight W023 strong-clipping inputs and all 40 W008 quiet/control programs completed. Strong inputs were regenerated with the exact original equations and RNG draw order, held only in memory, and raw hashes matched the original inputs. Original W026 strong/quiet future streams were reused from pinned scalar records; their selected-command past replays were fresh. W031 future streams were fresh. Quiet inputs were read-only memmaps. All 40 complete W031 quiet/diagnostic output hashes equal W026/W008, preserving all 32 stationary first/third passes with zero error degradation. The eight changing-control diagnostics retain their original two first-click Threshold-step misses and all later passes.

The past validation is the exact W028 method. For each selected float32 Output, a fresh C API core runs that Output constantly from frame zero, with the original other controls, gain reset to unity, and no Quick Match call, priming, extra reset, gain fitting, alignment or resampling. It stops immediately before the chosen original click. An independent raw-float meter computes `P += alpha*(power-P)`, `alpha=1-exp(-1/(rate*0.300))`; recent error is `10log10(Pout/Pin)`. Every output is compared as uint32 with a second fresh review-API core. Across both models and the DC/strong panels, **144 fresh counterfactual C API streams and 144 independent review-API streams compare 145,152,000 channel samples bit-exactly**. Every input EMA agrees with core/original statistics; maximum raw-float versus unrounded core output-power difference is 5.2835302e−8, below the frozen 1e−7 bound. All observed API latencies are zero and FP scopes restore their original state.

| Strong8 metric | W026 33 nodes | W031 65 nodes |
| --- | ---: | ---: |
| Recent first/second/third passes | 8/8, 8/8, 8/8 | 8/8, 8/8, 8/8 |
| Maximum absolute recent error, all commands | 0.018936637 dB | 0.004963883 dB |
| First mean absolute recent error | 0.006884192 dB | 0.001666104 dB |
| Third mean absolute recent error | 0.006770472 dB | 0.001494857 dB |
| Future first/second/third passes | 6/8, 7/8, 6/8 | 6/8, 7/8, 6/8 |
| Third mean absolute future error | 0.066478343 dB | 0.067029828 dB |
| Future clipped counts ≥.989999, first/second/third | 139273, 139377, 139303 | 138934, 139013, 138970 |

The five strong future misses are retained below. The denser bank improves recent matching without resolving later-content/window differences. Some future errors worsen, including the third-click mean above. Every per-case future sum, error, peak and clipping count remains in `cases/`; no clipped sample is omitted. Legacy ≥.99 counts are separate: W031's second-window total is 139012 rather than its ≥.989999 count of 139013.

| 96 kHz sparse-burst program / click | W026 recent | W031 recent | W026 future | W031 future |
| --- | ---: | ---: | ---: | ---: |
| Mix35 / 1 | +0.001440957 | +0.000526819 | −0.152900718 | −0.153800664 |
| Mix35 / 3 | +0.001857246 | +0.000680874 | +0.214233981 | +0.213036812 |
| Mix100 / 1 | +0.005313984 | +0.001651112 | +0.301460101 | +0.297777547 |
| Mix100 / 2 | +0.007059654 | +0.000439579 | +0.164940478 | +0.158277683 |
| Mix100 / 3 | +0.006276097 | +0.001018621 | −0.217271964 | −0.222524612 |

The independent scalar audit reconstructs the exact identity `future−recent = 10log10(Pout_future/Pout_recent) − 10log10(Pin_future/Pin_recent)` to 1.2906343e−15 dB. It separates the time windows without claiming that input variation alone causes every residual; command history and output response remain represented.

Because all prospective functional gates passed, the conditional engineering and unused-button checks ran. All **248 current E056 button-unused output hashes are exact**. Normal and ASan+UBSan builds both pass 675 unchanged Decimal analytic fixtures, seven guards, six rate/partition comparisons, covariance PSD checks, reset checks, and zero process/click/reset allocations. The independent preclip constant-Output oracle owns 65 fresh cores; across 12,220 node/checkpoint comparisons per build, maximum power error is 1.5308785e−10 and maximum normalized clipping-loss error is 3.2366988e−9, both below 1e−7. Leak detection is disabled because unsupported here.

The four 65-double bank arrays occupy 2080 bytes; the candidate core object occupies 247232 bytes. The frozen five-trial local Mac benchmark, 24000 frames per trial at 48 kHz, gives E056 median 580.658 ns/frame (range 578.984–583.288) and W031 median 807.948 (806.556–816.847): **1.3914×, about 39.1% more time**. This includes the same procedural input generation and 128-frame calls. It is a local relative cost diagnostic, not a pure DSP-cycle count or MPC CPU certification. Sanitized timings are retained separately.

The independent standard-library audit passes **2966 scalar/source/pin checks**. It reconstructs all 384 button branches/commands across both models, all warm/future RMS values and clipping bounds, recent errors, future/recent identities, output-parity coverage and source scope. Command reconstruction differs from stored float32 by at most 1.9286873e−15 dB. No DSP helper or frozen reducer is imported by the audit.

The complete coverage is 64 functional programs: 80 fresh future streams, 48 pinned original-33 future streams, and the 144+144 fresh past/parity streams above, plus 248 fresh unused-button streams and both engineering builds. Only scalar JSON, code, patches, private libraries and hashes are retained. No audio file or output corpus was written. All case input arrays were discarded casewise. No Waves/reference capture, Git/index action, production/UI edit, device operation, install or restart occurred. The 387-parameter wrapper, native/ARM/state/UI integration, click ownership, hardware CPU, listening/audible identity and installed IDX button algorithm were not tested or accepted here. Root owns any subsequent review or promotion. `candidate.patch` is against current E056; `density-only.patch` isolates the six changes against W026.
