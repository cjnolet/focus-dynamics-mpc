# Zero added latency preview, 0.5.0

The user requested significantly lower latency instead of reproducing standard IDX's delay, and suggested its realtime version. The installed `IDX LIVE Intelligent Dynamics Stereo` in WaveShell VST3 15.5 reports and measures zero samples at 44.1/48/96 kHz. Its twelve audio-control ranges, names, choices and fresh defaults match standard IDX. Its sound also differs, so removing the old Focus delay alone would not match it.

Focus 0.5.0 uses sixteen causal analysis bands and fifteen sixth-order Butterworth shelves. Fixed analog shelf crossovers and moving poles follow an original analytic model inferred from public audio behavior. Sixth-root and control tables are prepared before processing. The audio path has no FIFO, lookahead delay, block staging or fitted alignment offset. Its per-sample coefficient updates add no waiting block. Existing SDK parameter conversion still performs a few transcendentals per native callback; the Live core has none in its processing/reset path.

| Measurement | 0.4.2 | 0.5.0 |
|---|---:|---:|
| Added latency at 44.1 kHz | 1343 samples / 30.45 ms | 0 samples |
| Added latency at 48 kHz | 1343 samples / 27.98 ms | 0 samples |
| Added latency at 96 kHz | 2687 samples / 27.99 ms | 0 samples |
| Fresh active mean relative RMS error versus Live | 0.105746 | 0.060921 |
| Fresh active mean peak error | 0.049904 | 0.033560 |

The old comparison removes only its declared latency for analysis; the new processor never inserts it. No per-case timing or gain fit is used. All eight fresh active cases still fail the combined 1e-4 RMS/peak identity gate. The [independent report](LIVE-INDEPENDENT-VALIDATION-0.5.0.md) retains the individual regressions, event windows, frozen gates and limitations.

Independent core checks include 120 cold/conditioned impulse cases over six rates, plus 48 root checks over 44.1/48/96/192 kHz and buffers 1/37/128/512. Actual signed VST3 adds another 48 raw timing checks over that four-rate/buffer grid. Reported latency and onset are zero; neutral peaks occur at the input sample. Active peak timing is measured rather than fitted. Causal filter phase can move individual frequency components: one conditioned 125 Hz example has sampled group-delay values around −4 to +5 ms in both Live and Focus. This is not an audio buffering delay, nor a promise of zero device roundtrip.

Output and Mix smooth directly in linear amplitude/value over a measured 20 ms, beginning on the changed sample. Output/Auto Gain affect the wet branch. Live's final sample guard clips to ±0.99 even at partial Mix, Mix 0 and Bypass; the fresh over-unity range case is sample-exact. No lookahead limiter is used. The unchanged Hard/Soft Auto Gain law matches all four development pairs. Quiet Bypass observations support a 10 ms enter / 20 ms leave response; broader switching histories remain approximate.

The actual native wrapper passes 96 automation comparisons with zero sample difference and preserves UID/parameters/programs/state. Signed VST3 passes all 12 fresh replays, 34 segments and 22 event windows, with maximum core/wrapper peak difference about 1.04e-6. Sixty-three additional wrapper contracts pass at their exposed physical values; 61 also meet the 1e-5 gate against the original requested float render. Two Hi-Shelf noise cases differ by 0.000207/0.000278 because JUCE exposes Output `4.47e-7`, Priority `6.00000048`, Tilt `−2.99999976` for requests 0/6/−3. Rerendering those exact public Focus state values is bit-exact. Both original residuals remain recorded. No IDX reference setting is replaced with a Focus readback.

The native Quick Match audit exercises 72 actions in 24 cases. Every action preserves other persistent controls and resets the button; all ten full-wet cases below limiting match input RMS within 0.00137 dB after one click. Overall, 12/24 match after one click and 16/24 after three. Partial Mix and clipping remain limits; this does not verify IDX LIVE's exact action/window. The version-aware audit traces the new double-precision meter without relaxing its original tolerance; the earlier float-tracer mismatch is preserved locally.

All three current CTests and ASan/UBSan checks pass. Native, ARM32 and ARM64 validation and final archive/signature results are recorded in the separate build report. Desktop simulator CPU is about 1.3% of one core at 44.1 kHz; this is not an MPC CPU measurement. New DSP has not been installed on hardware. Parameter state remains compatible, but the new causal engine deliberately renders differently from older DSP versions.

Reference PCM, dense arrays and recovered responses remain local and ignored. Historical Standard kernels/limiter helpers are not used by the 0.5.0 audio path. The current sparse tests target Live; archived Standard tests require explicitly supplied frozen Standard headers.

Final provenance: [build/source/artifact hashes](measurements/2026-12-16-build-0.5.0.json), [independent ZIP audit](measurements/2026-12-16-package-audit-0.5.0.json), [raw signal-timing scalars](measurements/2026-12-16-signal-latency-0.5.0.json), [native Quick Match](measurements/2026-12-16-native-quickmatch-0.5.0.json), [VST3 physical mapping/parity](measurements/2026-12-16-vst3-static-0.5.0.json).
