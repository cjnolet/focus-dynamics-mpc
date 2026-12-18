# Parallel whole-edge realization experiments E046–E050

Five distinct complete-sixth-order realizations were frozen before tests. All three original Butterworth SOS are represented as parallel conjugate-pole pairs; all other main f0 source stays identical. This is a different modulated architecture from prior cascaded modal/SVF experiments.

| Experiment | Realization | Strict losses | Original material records | Clip cases | Switching failures | Outcome |
|---|---|---:|---:|---:|---:|---|
|E046|parallel residual DF1|5|6|1|7/48|REJECT|
|E047|parallel residual DF2T|4|5|1|9/48|REJECT|
|E048|output-modal|4|5|1|0/48|REJECT|
|E049|input-modal|0|20|1|0/48|REJECT|
|E050|factored vanishing residue|0|18|1|0/48|REJECT|

All original engineering and oracle failures remain unchanged and pinned. The original frequency oracle fails one1980-bin point because it combines stored-coefficient quantization and cancellation. At192kHz/60Hz/ratio.1/DC, original stored coefficients give gain1000000.009763595; a4194304-frame original whole-Shelf DC run settles at1000000.009748795. The old binary64 unnormalized polynomial returns1000000.013793865. The stable ideal formula returns1000000; that ideal value is not substituted for actual original coefficients. An independently frozen Decimal80 exact-coefficient transfer evaluation passes all1980 unchanged bounds, worst .976386118 of the bound. Parent explicitly authorized same-model diagnostic continuation; models, gate and tolerance did not change.

Each normal/sanitized engineering run tests120 actual whole-Shelf time responses,975 finite/stable/distinct pole domains and48 switching cycles. The original unused ShelfSection is byte-identical and does not stand in for changed-object checks. All declared finite Common8 cases, original named windows, first480/882 aliases and two11-second noQuickMatch diagnostics are retained. Qualified-only full224 and D01/D06 expansion is unexecuted for failing panels.

Main f0 baseline module and all224 bitexact/scalar verification are reused. No baseline224 was rerendered or duplicated. Saved candidate arrays were independently rescored. Original pin-producer stdout mistake is retained with its additive harness-only correction before tests.

Input-relative L/R onsets and API0, raw37-vs128 and warm-reset comparisons are reported separately from filter/control timing. No FIFO, fitted delay, gain/phase/time fit, reference load, native/ARM/device deployment, Git mutation or listening claim occurred. Canonical224/Common8 are seen development data, not fresh acceptance.

Authoritative experiment results (`EXPERIMENT-RESULTS.json`; see evidence policy) · saved-array audit (`SAVED-ARRAY-AUDIT.json`; see evidence policy) · source parity (`SOURCE-PARITY-AUDIT.json`; see evidence policy) · original oracle outputs (`ORIGINAL-ENGINEERING-OUTPUT-PINS.json`; see evidence policy) · actual coefficient transfer (`QUANTIZED-TRANSFER-CHECK.json`; see evidence policy)
