# FOCUS Dynamics controls

FreqHeads FOCUS includes a stereo DSP core, native MPC adapter, desktop VST3 and command-line renderer. The control contract follows the installed IDX Intelligent Dynamics Stereo VST3. The MPC has MAIN and PRIORITY touchscreen pages with Q-Link groups; the desktop VST3 has a generic parameter panel and Quick Match button.

| IDX control / JSON key | Range / choices | Default |
|---|---|---|
| Bypass / `bypass` | false, true | false |
| Threshold / `threshold` | -48 to 0 dB, effective 0.1 dB ticks | 0 dB |
| Auto Gain / `auto_gain` | `Manual `, `Auto ` | `Auto ` |
| Output / `output` | -30 to +24 dB | 0 dB |
| Speed / `speed` | 1 to 400 ms | 10 ms |
| Knee / `knee` | `Hard `, `Soft ` | `Soft ` |
| Priority / `priority` | -18 to +18 dB | 0 dB |
| Tilt / `tilt` | -12 to +12 dB | 0 dB |
| Mix / `mix` | 0 to 100 percent | 100 percent |
| Priority Freq / `priority_freq` | 20 to 20000 Hz | 1000 Hz |
| Priority Type / `priority_type` | `Bell `, `Lo-Shelf `, `Hi-Shelf ` | `Bell ` |
| Priority On/Off / `priority_on_off` | `Off `, `On ` | `On ` |

Trailing spaces in enum strings come from IDX's VST3 interface and are intentionally preserved in settings files. Frequency and speed use physical units; they are not normalized values. Knob movement curves and display quantization are framework-specific; the control contract shares the same physical values and ranges.

Lower Threshold to increase attenuation. Zero disables dynamic attenuation. Speed controls detector response; Knee selects the Hard or smooth Soft transfer curve. The priority band shifts the frequency-dependent threshold, with its overall profile normalized. Its frequency and gain correspond to dragging the graph handle; its three shapes correspond to the shape selector. Positive Tilt favors low-frequency attenuation. Priority On/Off disables the shaped priority band; Tilt remains active and pivots at 1 kHz independently of Priority Frequency. These are approximations of IDX's behavior, pending further characterization.

Auto Gain uses separately measured makeup curves: `max(0, (-threshold - 2.4) / 4.14)` dB for Soft knee and `max(0, (-threshold - 14.4) / 3.05)` dB for Hard knee. Output and automatic makeup affect only the wet signal, before Mix blends it with dry audio. Combined wet gain and Mix each follow a measured 20 ms smoothing response. The stereo lookahead limiter has an approximately -0.1 dBFS ceiling fitted to the measured reference. Limiter matching is improved but not exact. Bypass returns dry audio with the reported plugin delay.

`Dynamics::quickMatch(parameters)` adjusts Output using recent stereo input/output power. The desktop wrapper publishes the changed Output value to the host; the MPC exposes a momentary Quick Match action. `gainReductionDb()` exposes band reductions for a future spectrum graph. These methods must be read on the audio thread or via a synchronized copy.

The previous Amount, Input and Delta controls have been removed from the public parameter contract. IDX factory Bank presets, MIDI controls and visual meters remain unavailable. Four original FOCUS starting presets are included on MPC. Saved settings from the previous prototype require updating to the new parameter names and units.

See [BUILD.md](BUILD.md) for rendering audio and [COMPARISON.md](COMPARISON.md) for direct reference comparisons. Listening on level-matched music and hardware testing are still required.

The 0.4.2 engine reports 1343 samples of latency at 44.1/48 kHz and 2687 at 96 kHz. Dry Mix and bypass preserve that timing. See [the routing report](LIMITER-MIX-0.4.2.md) for measured improvements and remaining differences.

The structural detector updates continuously. Threshold, Knee, Output/Auto Gain and Mix have measured smoothing; a near-zero gain-range limit returns Threshold smoothly to no attenuation. Threshold displays use the same effective tenth-dB values as the DSP. Finite waveform differences remain.

Mix uses the measured blend before and around the limiter. Partial Mix can exceed its nominal ceiling at high Output. The limiter shape and Bypass transitions remain approximate; see the routing report for the tested scope.
