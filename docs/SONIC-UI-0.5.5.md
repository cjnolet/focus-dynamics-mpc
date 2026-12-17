# FOCUS 0.5.5: single-page MPC UI and Knee correction

Version 0.5.5 combines the user-confirmed 0.5.4 touchscreen layout with the independently reviewed fractional-Knee transition correction. It retains the installed 0.5.0 outer audio shelf endpoints. The full 0.5.2 transplant and later experimental DSP candidate failed individual regression guards against the installed engine and are excluded.

The UI provides blue input and purple output stereo meters with integrated gain handles, readable knob-face values and drag targets, compact Knee/Auto Gain/Priority switches, a centered Tilt wheel and independent spectrum Off/Live/Freeze controls. Priority Off grays and disables the graph target and shape buttons. See [the layout guide](UI-ONEPAGE.md).

## Sonic regression evidence

The actual 387-parameter MPC wrapper was replayed against 199 existing private IDX reference streams, preserving all 2,958 full and named measurements, original controls and event frames. No time, phase or gain adjustment was fitted. These previously seen streams are development and regression evidence, not fresh acceptance or a listening test.

| Check | Knee-only result against installed DSP 0.5.0 |
| --- | --- |
| Lost strict passes | 0 |
| Material regressions | 0 |
| Preserved strict measurements | 618; candidate has 619 |
| Positive RR/peak deltas retained | 206 |
| Native wrapper vs core at actual exposed controls | All 199 streams bit-identical |
| Equal-weight mean relative RMS error | 0.179238814554 → 0.178955167237 |
| Equal-weight mean absolute RMS error | 0.011255364993 → 0.011232774109 |
| Equal-weight mean peak error | 0.105169912829 → 0.104895396566 |

All three mean gates also pass when excluding the previously declared q2 stress case. A strict pass requires both relative RMS and peak error at most `1e-4`. Every full and named view preserves strict passes and limits any RR or peak increase to `max(0.001, 0.05 × baseline)` with the previously frozen floating-point allowances. The positive deltas remain in the ledger; a passing material guard does not mean every sample improves.

The sparse observed Knee regression performs 61,451 checks. Its six-anchor error norm is 0.9404003143 times the frozen prior norm, about 5.96% lower for that restricted anchor set. This is a small partial correction. It is not a percentage of perceptual similarity, and FOCUS is not sonically identical to IDX.

## Compatibility and engineering

FreqHeads, UID `FQsg`, four programs, all 387 parameter IDs and their order, state version 2 and the 8,944-byte state format are preserved. Input Gain remains at 384 and the input meters at 385/386. Input trim and the spectrum display add no fixed signal delay.

The same DSP/UI source passed 96 native automation comparisons across fixed and irregular blocks, in-place processing, reset and state events; 48 bidirectional state restores; 12 program-name comparisons; and seven UI checks. Reported and measured native latency is zero at 44.1, 48 and 96 kHz. The final version 505 build passes native/ARM32/ARM64 SDK builds, five CTest tests, seven UI tests, 96 native automation comparisons and 48 cross-version restores. Its native outputs reproduce the accepted Knee-only arrays bit-for-bit in all 199 cases. The checked-in validation summary records these checks.

UI 0.5.4 was installed and its knob gestures confirmed by the user. The 0.5.5 DSP update has not been installed on hardware. MPC CPU behavior and project migration for this DSP update remain unverified. The inherited Match, bypass transition and final output guard limitations remain. Reference audio, dense reference arrays, plugin binaries and local device records are excluded from source publication.

Independent partial-integration review SHA-256: `f86f1241a2fc4308be60aeb6732722c1152b40bdfed8b992f1a5b7b10e15b975`.
