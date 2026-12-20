# FOCUS Dynamics controls

FreqHeads FOCUS includes a stereo DSP core, native MPC adapter, desktop VST3 and command-line renderer. This unreleased checkpoint targets the installed IDX LIVE Intelligent Dynamics Stereo VST3. The MPC has a single touchscreen page with Q-Link groups; the desktop VST3 has a generic parameter panel and Quick Match button.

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

Lower Threshold to increase attenuation. Zero disables dynamic attenuation. Speed defaults to 10 ms; clockwise movement increases milliseconds from 1 to 400 and slows the response, matching the observed IDX Live direction. Speed controls detector response; Knee selects the Hard or smooth Soft transfer curve. The priority band shifts the frequency-dependent threshold, with its overall profile normalized. Its frequency and gain correspond to dragging the graph handle; its three shapes correspond to the shape selector. Positive Tilt favors low-frequency attenuation. Priority On/Off disables the shaped priority band; Tilt remains active independently of Priority Frequency. These are approximations of IDX's behavior, pending further characterization.

Auto Gain uses separately measured makeup curves: `max(0, (-threshold - 2.4) / 4.14)` dB for Soft knee and `max(0, (-threshold - 14.4) / 3.05)` dB for Hard knee. Output and automatic makeup affect only the wet signal, before Mix blends it with dry audio. Combined wet gain and Mix each follow a measured 20 ms smoothing response. The Live engine's final sample guard clips to ±0.99 after Mix, including Mix 0 and Bypass. It has no lookahead. Bypass blends toward dry without adding signal buffering.

`Dynamics::quickMatch(parameters)` proposes an Output adjustment from a filtered rectified input/output observer. The wrappers apply the match through their serialized authority path, retaining Output precision and observer state where supported. The desktop wrapper publishes the changed Output value to the host; the MPC exposes a momentary Quick Match action. `gainReductionDb()` exposes band reductions for a future spectrum graph. These methods must be read on the audio thread or via a synchronized copy.

The earlier core prototype's Amount, Input and Delta controls are absent from the shared IDX control contract. The MPC adapter separately provides a FOCUS-only Input trim that defaults to unity. IDX factory Bank presets, MIDI controls and visual meters remain unavailable. Four original FOCUS starting presets are included on MPC. Saved settings from the previous prototype require updating to the new parameter names and units.

See [BUILD.md](BUILD.md) for rendering audio and [COMPARISON.md](COMPARISON.md) for direct reference comparisons. Listening on level-matched music and hardware testing are still required.

The 0.5.0 engine reports and measures zero added plugin latency. It targets IDX LIVE instead of copying standard IDX's delay. Filter phase and attack/release still affect timing; device/audio-interface roundtrip is separate. See [the current report](LOW-LATENCY-0.5.0.md).

The causal detector updates continuously. Threshold, Knee, Output/Auto Gain and Mix are smoothed; Threshold displays use the same effective tenth-dB values as the DSP. Finite waveform differences remain.

Mix blends dry with the gain-adjusted wet path before the final guard. Quick Match applies a bounded Output change for a quick A/B comparison using its measured observer; Auto Gain remains a separate threshold-dependent control. The [72-check recent-level report](QUICK-MATCH-RECENT-VALIDATION.md) belongs to the predecessor, not this observer. [Current checkpoint evidence](EXPERIMENTAL-IDX-LIVE-H100.md) distinguishes captured button workflows from unqualified GUI, state and hardware paths. Later audio can change the level offset.

The MPC graph line shows the engine's **relative per-band threshold targets**, using the left-hand +/-48 dB scale. Negative values lower a band's threshold; positive values raise it relative to the flat-priority setting. The engine normalizes the full profile, so changing one shelf can change thresholds in the opposite range too. The line uses the engine's held Priority/Tilt targets and detector-band centers, with log-frequency interpolation between them. It shows static targets, not smoothed current weights, an EQ response or measured gain reduction. Actual reduction also depends on the input and other dynamics controls.

The bullseye independently edits requested Priority frequency and gain, using the right-hand +/-18 dB scale. It need not lie on the DSP line. Below 55 Hz the bullseye retains its requested frequency while the engine's Priority kernel uses its 55 Hz floor. With Priority Off the gray curve omits the stored shape; independent Tilt remains visible. [Display correction and validation](MPC-DSP-TARGET-DISPLAY.md).

The Threshold touchscreen dial runs from 0.0 dB at its left end to -48.0 dB at its right end: turn it up for more compression. Q-Links and Knob FX retain the host's original direction; the numeric dB setting remains the same. See [the unreleased control corrections and hardware checks](MPC-CONTROL-FIXES.md).
