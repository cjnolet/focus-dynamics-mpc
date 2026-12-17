# Quick Match: current-main functional matrix

**The predeclared one-click level goal fails.** This is an unchanged-FOCUS behavioral experiment, not an IDX comparison or a DSP candidate. Quiet full-wet passes 10/12 cases; the two 48 kHz stereo tone/noise cases remain about 0.24 dB too quiet after one and three clicks. No source correction is proposed.

Source is an exact private archive of main `14090be2b0d0f14ff5ecdd95071d424c13d2b05a`, dynamics SHA `58c4f8620dea4dc4a523f289d8ef76be67834e1222bdfb02a19556260e4cd2a9`. The production source, indices, MPC wrapper/UI, versions, controls, state, devices and installed artifacts were untouched. This core-only harness does not certify the native ABI, 387 IDs, 8,944-byte saved state or UI button behavior. The current native source's momentary Quick Match parameter calls this same core action after its audio block; native format/source acceptance remains separate.

## Fixed protocol

`PLAN-FREEZE.json` was written before any output, SHA `3858603dad884e82a8a5fbddfc6ea90a5270bbd9fa8270c45f84f707f0401d31`. It fixes 72 matrix cases: 44.1/48/96 kHz × Mix 0/35/100 × Manual/Auto Gain × coherent stereo 1 kHz sine/deterministic stereo tone-noise × quiet/strong-Output strata. Quiet input peaks are at most 0.25; strong inputs are four times quiet, with initial Output +24 dB. Quiet initial Output is −6 dB. Threshold −18 dB, Soft Knee, Speed 10 ms and neutral Priority/Tilt stay fixed. Auto Gain and Quick Match are distinct controls.

Each fresh core processes three seconds of a fixed one-second repeating input. A single call to unchanged `LiveDynamics::quickMatch` changes Output; the same input then renders for two seconds. The scored stereo RMS is the last second, after one second of settling (and beyond the declared 20 ms earliest exclusion). A separate 20–1,020 ms diagnostic is retained. Two more clicks follow, each with its own two-second render. No normalization, waveform alignment, gain fit or dropped clipping frames is used. The threshold is absolute input/output RMS error ≤0.1 dB; positive means output louder.

Two fresh three-second endpoint renders at Output −30/+24 dB record whether input level is bracketed. They describe gain authority without solving for a fitted Output. Three additional over-unity cases test an impossible ceiling target; six silent cases test the silence guard. Eighteen fixed representatives rerun with 37-frame blocks versus 128.

## Results

| Matrix stratum | Cases | One-click error, dB | One / three clicks within 0.1 dB | Three-click error, dB |
|---|---:|---:|---:|---:|
| Quiet, Mix 100 | 12 | −0.24121 to +0.000169 | 10 / 10 | −0.24116 to +0.000200 |
| Quiet, Mix 35 | 12 | −2.17564 to −0.79781 | 0 / 0 | −1.38630 to −0.39398 |
| Strong Output, Mix 100 | 12 | +3.66183 to +7.85187 | 0 / 0 | +0.16953 to +2.51375 |
| Strong Output, Mix 35 | 12 | +2.79673 to +6.26785 | 0 / 0 | +1.15707 to +2.03264 |
| Mix 0, both strata | 24 | exactly 0 | 24 / 24 | exactly 0 |

The 24 Mix-0 passes were already dry and matched before clicking; Output has no wet-path authority there. Small measured-knob drift is retained in the JSON. The full 72-case total is 34/72 after one click and 34/72 after three; it must not be described as 34 effective corrections.

All 24 quiet nonzero-Mix cases are nonlimiting and bracket input at the Output endpoints. Fourteen miss the one-click objective: all twelve partial-Mix cases plus the two full-wet 48 kHz tone/noise cases. All 24 strong nonzero-Mix cases start with limiting and bracket the target; three clicks improve them but none reaches the target. No failing record is omitted.

The two quiet full-wet failures are `r48000-mix100-manual-tone_noise-quiet` (−0.241209 dB) and `r48000-mix100-auto-tone_noise-quiet` (−0.241183 dB). An additive diagnostic reconstructing the existing 300 ms recent-power meter from saved audio finds correction offsets 0.241211/0.241183 dB smaller than those needed by the fixed one-second RMS objective. This accounts for these observed residuals without a new render or gain fit; it does not identify IDX's meter/window or authorize a new estimator.

The three 1.6-peak sine cases have input RMS ≈1.13137, above the absolute 0.99 output ceiling. They are unreachable, remain at the +24 dB Output bound on all nine actions, and retain errors −1.75934 to −1.76936 dB. They are descriptive failures, not waived feasible-goal passes.

All 243 primary actions change only Output, keep it finite/in range, and preserve the other core controls bitwise. All six silence cases retain Output bitwise across all three clicks and render zero audio. All 18 block partitions produce bit-identical complete audio streams and click values. All outputs are finite and core-reported latency remains zero; no new signal-onset measurement was performed here.

## Evidence and limits

`RUN.json` contains all 81 cases, 243 primary actions, initial/early/late stereo and channel RMS, peaks, clipping counts, Output deltas/bounds, endpoint probes and all failures. `MATRIX.csv` provides one row per action. All raw rendered frames and input periods remain local in `outputs/` and `inputs/`. `SOURCE-LIBRARY-MANIFEST.json` pins the unmodified archive, test source/compiler and library; host-library SHA is `6c7708994d54967394d49b71b6639cf72f746c6aabc0586d2fcb524f7bf57f4b`.

`SAVED-ARRAY-AUDIT.json` independently indexes the combined saved streams and reproduces all 717 scored windows exactly, rechecks all 18 complete block pairs, source pins and original output payload pins. The runner printed its final summary after initial pin creation; the audit preserves that initial manifest and verifies its exact log prefix plus the final-summary-only append. `FINAL-PINS.json` seals the completed artifacts.

The historical public IDX editor/parameter feasibility attempt could not identify or click Quick Match; the exact installed IDX LIVE action, correction window and one-click behavior remain unverified. No Waves/reference loads, GUI attempts, oracle queries, new reference audio, hardware actions, production edits, push or deployment occurred. These results establish neither sonic identity nor full workflow acceptance. Keep the partial-Mix/limiting and recent-power/RMS mismatches visible until reference Quick Match behavior is measured through an authorized usable interface.
