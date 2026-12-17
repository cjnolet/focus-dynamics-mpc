# Current-main MPC native precision: 25-stream extension

**Format parity passes at actual exposed controls; original-nominal precision fails. No promotion or sonic-identity claim.** This engineering experiment extends the actual 387-parameter MPC wrapper coverage to the already-seen Limited17 + AutoGain8 streams. It changes no DSP, wrapper, UI, production checkout, reference plugin or device.

## Results

- All **25 native streams are uint32-bit-identical** to current-main CAPI `b95a63a1…` at the actual exposed float controls read from native state. All **1,525 records** (25 full + 1,500 original named windows) have zero actual-exposed RR/peak error.
- Against that same CAPI's authoritative **original nominal requests**, **8 full streams / 136 full-and-named records fail** the unchanged RR/peak `1e-5` precision diagnostic. Nominal controls and failures are retained, without substitution.
- The unchanged native/core state contract passes: **387 ordered IDs, 15 persistent controls, four programs, UID FQsg, FreqHeads, state v2 / 8,944 bytes**. All reported latencies are zero. Input, cached IDX reference, nominal core, native and exposed core all have first SIDE onset at **frame 0 in every stream**, both at exact nonzero and `1e-12` thresholds. These are signal-onset measurements, not an attack-time interpretation.
- Four fixed new cases × six engineering modes = **24 bit-exact comparisons**: irregular blocks `1/37/511/64/257/128`, in-place, suspend/resume reset after warmup, same-505 saved-state restore, old-504→505 restore, and 505→old-504 restore. Cross-version state audio is compared to each destination's own DSP baseline; no old/new DSP equality is required. All saved chunks remain available.

### Original-nominal full-stream failures

| Case | Native vs nominal RR | Peak error |
| --- | ---: | ---: |
| stress-f2-r096000-s0 | 0.002123381 | 0.01096749 |
| stress-f3-r096000-s0 | 0.02155182 | 0.1090511 |
| stress-f3-r096000-s1 | **1.981727546** | **1.980000019** |
| stress-f3-r192000-s0 | 0.006545792 | 0.01680785 |
| stress-f3-r192000-s1 | 0.004337413 | 0.04757887 |
| guard-auto-soft-r192000 | 0.00005439470 | 0.002534270 |
| auto-active-soft-manual-r096000 | **1.725645778** | **1.980000019** |
| auto-active-soft-auto-r096000 | **1.725645769** | **1.980000019** |

There are 96 segment/control differences from nominal CAPI binary32 values. For the five stress cases, native exposes Priority `6.999999046325684` instead of `7`, and frequency `1300.000244140625` instead of `1300`. In the AutoGain cases it exposes Speed `22.999996185302734` instead of `23`, with Output differences around `1e-6` dB. Tiny joint representation changes can therefore correspond to very large output differences in this unchanged core. This experiment does **not** isolate an individual control as the cause or identify a new vendor DSP law. It verifies that the observed native result is reproduced exactly by the current core at those actual controls.

For transparency, comparing native to the original-nominal current-main baseline using the unchanged cached IDX references produces **0 strict losses, 21 material RR/peak records, and 5 cases with increased unexpected-ceiling samples**. These diagnostics remain in `SUMMARY.json`; engineering parity does not waive them. Some native differences reduce an existing large reference error while still being large nominal-representation failures.

Unexpected-ceiling channel-sample increases at `.989999` with reference below `.9` are: stress-f3-r096000-s0 `136827→138240`; stress-f3-r192000-s0 `20812→20914`; stress-f3-r192000-s1 `686902→687543`; both Soft96 AutoGain cases `1356→1377`. All clipped frames remain in the original arrays and metrics; compressed exact frame/channel masks are also saved. All **32 zero-reference-energy / undefined-RR / denominator-floor records** retain their original flags.

## Provenance and protocol

Main commit is `14090be2b0d0f14ff5ecdd95071d424c13d2b05a`. Private `git archive` source has dynamics `58c4f862…`, the old 0.5.0 audio shelf endpoints and bounded Knee correction. Its eight core headers and MPC files match the previously verified native-505 build source. The reused native module SHA-256 is `bbb1b49807d0a7ded33a5d1dbce4e5f2c13febd3ae721a3012b693f3406dba78`; current-core CAPI is `b95a63a145d0fcbc8566ea1e4121d06e21177aaf1b6c10dc470dcbcbf209f2cd`. The old-504 cross-state module is frozen `d7779bc1…`; it is used only for compatibility checks.

Before native output, `PLAN-FREEZE.json` pinned hypothesis, controls, inputs, references, current-main baseline arrays, source, modules, host and helper files (420 pins). `EXECUTION-FREEZE.json` then pinned the complete runner. Primary replay uses fresh instances, complete original arrays and raw 128-frame calls shortened only at original bounds. No alignment, normalization, gain/time/phase fitting, input reselection, new reference queries or production source edits occurred. The native callback harness is a private extension of the previously verified 505 host; its raw128 witness output also matches the original host byte-for-byte.

An outer command timeout interrupted the second native render. `INTERRUPTION-RESUME-FREEZE.json` preserves the first completed result and partial second artifacts, freezes an additive resume and keeps the original runner/plan unchanged. The completed first result was reused; the incomplete second render was not scored. All original protected pins still match. `SAVED-ARRAY-SELF-CHECK.json` independently recomputes nominal scalar errors from saved arrays and verifies all 25 native/exposed byte arrays; this is a second implementation by the same agent, not an independent reviewer.

`RUN.json` contains all 25 cases, all 1,525 records, all 136 nominal diagnostic failures, readback differences, latency/onset evidence and output pins. `SUMMARY.json` adds compact gates, clipping, reference comparisons and all failures. `SOURCE-MODULE-MANIFEST.json` contains source/module provenance; `FINAL-OUTPUT-PINS.json` seals local outputs. The lane is ignored by Git. No fresh sonic acceptance, listening result, ARM build, MPC CPU result or hardware install is claimed.
