# Focus Dynamics controls

FreqHeads Focus Dynamics includes a stereo DSP core, native MPC adapter, desktop VST3 and command-line renderer. The control contract follows the installed IDX Intelligent Dynamics Stereo VST3. The MPC has MAIN and PRIORITY touchscreen pages with Q-Link groups; the desktop VST3 has a generic parameter panel and Quick Match button.

| IDX control / JSON key | Range / choices | Default |
|---|---|---|
| Bypass / `bypass` | false, true | false |
| Threshold / `threshold` | -48 to 0 dB | 0 dB |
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

Lower Threshold to increase attenuation. Zero disables dynamic attenuation. Speed controls the detector and gain smoothing time; Knee controls the transition into compression. The priority band shifts the frequency-dependent threshold. Its frequency and gain correspond to dragging the graph handle; its three shapes correspond to the shape selector. Positive Tilt favors low-frequency attenuation. Priority On/Off disables the priority curve. These are approximations of IDX's behavior, pending further characterization.

Auto Gain uses a curve measured through the reference plugin: `max(0, (-threshold - 2.4) / 4.14)` dB. Output applies a manual trim and Mix blends dry and processed audio. The current output ceiling is a hard clamp at -0.01 dBFS; IDX's limiter behavior is not reproduced. Bypass returns the input unchanged.

`Dynamics::quickMatch(parameters)` adjusts Output using recent stereo input/output power. The desktop wrapper publishes the changed Output value to the host; the MPC exposes a momentary Quick Match action. `gainReductionDb()` exposes band reductions for a future spectrum graph. These methods must be read on the audio thread or via a synchronized copy.

The previous Amount, Input and Delta controls have been removed from the public parameter contract. IDX factory Bank presets, MIDI controls, input meters and live spectrum traces remain unavailable. The native MPC Output Stage includes stereo output peak meters. Four original Focus Dynamics starting presets are included on MPC. Saved settings from the previous prototype require updating to the new parameter names and units.

See [BUILD.md](BUILD.md) for rendering audio and [COMPARISON.md](COMPARISON.md) for direct reference comparisons. Listening on level-matched music and hardware testing are still required.
