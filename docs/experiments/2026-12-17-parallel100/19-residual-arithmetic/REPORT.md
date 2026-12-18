# Residual-arithmetic experiments E091–E095

Five fixed arithmetic algorithms were tested on the immutable E056 state policy. Each has its own prospectively frozen source, library and outcome. These are not coefficient/tau sweeps; parameter cases and duplicate windows are not counted as additional experiments.

| Experiment | Method | Full streams | Strict losses | Material records | Clip-convention increases | Exact streams to E056 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| E091 | Neumaier corrected residual dot product | 224 | 0 | 0 | 0 | 148 |
| E092 | Persistent two-component residual recurrence | 224 | 0 | 0 | 0 | 153 |
| E093 | Magnitude-ordered residual dot product | 224 | 0 | 0 | 0 | 147 |
| E094 | Local error-free product and two-component sum | 224 | 0 | 0 | 0 | 157 |
| E095 | Symmetric and antisymmetric numerator decomposition | 224 | 0 | 0 | 0 | 149 |

The large improvement against main is inherited from E056: its residual state policy removes the q2 burst and preserves startup. The independent audit also compares each new arithmetic method directly with E056, so those gains are not credited to compensation or summation order. Source-development gate passes remain research outcomes; root acceptance, fresh reference and actual native/ARM compatibility are separate.

E091 corrects a five-term sum with Neumaier compensation. E092 propagates a two-component residual history through feedback, using error-free TwoSum and product residuals; both components follow every E056 reset, first-return projection and sustained-unity clear. E093 stably sums the five terms in increasing magnitude order. E094 uses local error-free products and two-component accumulation but returns to a one-component history each sample. E095 factors the feedforward numerator into symmetric and antisymmetric input combinations. The exact derivations and distinction from prior explicit-FMA grouping are in DERIVATION.md.

All declared fixed Common8 streams, original named windows, first480/882 prefix aliases, two eleven-second no-Quick-Match runs and raw37/128 partitions are retained. Qualifiers receive the full224 replay with all4259 named windows and every original clipping-count convention, zero-energy/undefined flag and required nested mean. No fit, alignment, resampling, extra reset, hidden priming, clipped-sample omission or audio FIFO was used. Prefix aliases do not become independent faults.

Normal and ASan/UBSan engineering cover480 static section/cascade comparisons with the unchanged1e-8+1e-8*referencePeak bound,2925 coefficient/domain rows,144 switching cycles of262144 samples,1764 arithmetic fixtures checked independently with Decimal80, and16 whole-core variable-block/reset/onset rows. Fixed-pole stability and synthetic cycles do not prove stability for arbitrary time-varying controls. Decimal arithmetic accuracy does not establish the vendor model or audible equality.

The initial orchestration allowed300seconds per model. E092 hit that budget after69 closed canonical streams, with all engineering/Common8 checks complete. The original failure remains in EXECUTE.stderr. RESUME-PLAN.json pins those69 arrays and JSON rows; only the155 unexecuted streams resumed under900seconds. E093–E095 ran independently in a second sequential lane, at most two runtime jobs. No model, numerical gate or completed output changed. Walltimes are desktop diagnostics and do not establish MPC CPU headroom.

Source parity proves that only live_shelf.hpp changes: the seven other DSP headers, FreqHeads/FQsg,387 ordered IDs,15 persistent controls,four programs,statev2/8944bytes,version505 and UI are untouched. This lane performs no new actual native/ARM/state/UI runtime test, Waves load, device install/restart, production edit or Git mutation. API latency and source-relative onsets are checked separately from detector/filter timing.

All cached references are seen development. No listening or ABX occurred, and exact or audible sonic identity is not established. E056’s additional D01 near-silent SIDE diagnostics remain open and are not waived by these arithmetic tests. Raw audio, dense arrays, binaries, debug bundles and source archives remain local. SUMMARY.json, individual EXPERIMENT-RESULT.json files, original plans, own patches, audit and final pins preserve the complete result.
