# Focus DX user guide

This guide describes the current Focus DX source. See [Install](INSTALL.md) for the published download and upgrade instructions. Earlier **Focus Dynamics 1.0.0** downloads keep their original name and artwork.

The next build aligns Input/Output gain and meters at **-60 to +12 dB**, with
gain defaulting to **0 dB**. Published 1.2.0 has the previous -30 to +24 dB gain
range and -60 to +6 dB meter range.

The interface uses native MPC graphs, knobs, faders and meters to reduce
artwork memory. Knob faces follow your MPC's theme; the control ranges, labels
and readouts remain as described below. The README preview is an offline
approximation. The 1.0.0 download retains its original artwork.

## Start with a track

Choose **Full Reset**, play a representative section and lower Threshold until the amount of control feels useful. Start with Soft Knee and the default 10 ms Speed. Adjust Priority or Tilt to guide the frequency balance, then use Match and Bypass to compare levels and tone.

## Controls and defaults

These are the **Full Reset** settings.

| Control | Range or choices | Default |
|---|---|---|
| Input | −60 to +12 dB | 0 dB |
| Threshold | −48 to 0 dB | 0 dB |
| Speed | 1 to 400 ms | 10 ms |
| Knee | Hard, Soft | Soft |
| Priority gain | −18 to +18 dB | 0 dB |
| Priority frequency | 20 Hz to 20 kHz | 1 kHz |
| Priority shape | Bell, Low-Shelf, High-Shelf | Bell |
| Priority | Off, On | On |
| Tilt | −12 to +12 dB | 0 dB |
| Auto Gain | Off, On | On |
| Output | −60 to +12 dB | 0 dB |
| Mix | 0 to 100% | 100% |
| Bypass | Off, On | Off |
| Spectrum | Off, Live, Freeze | Off |
| Match / Quick Match | Press to adjust Output | Momentary action |

**Threshold** sets the amount of dynamic control. Lower values produce stronger compression; 0 dB stops dynamic attenuation. On the touchscreen, the dial runs from **0 dB at the left end to −48 dB at the right end**: turn clockwise or drag upward for more compression.

**Speed** controls how quickly the processing reacts and recovers. **Clockwise increases the time from 1 to 400 ms and makes the response slower.** The default is **10 ms**.

**Knee** changes how compression engages. Soft eases into the action; Hard gives a firmer transition.

**Input** sets the level feeding the effect. **Output** adjusts the processed level. **Mix** sets the balance from the dry setting at 0% to full processing at 100%. Output and Auto Gain act on the processed level before that balance. Watch the meters while setting gain.

Use **Bypass** for an A/B comparison of the effect.

Peak protection remains active at **Mix 0%** and with **Bypass on**, so very hot signals may still be limited.

## Priority, Tilt and the graph

Drag the bullseye horizontally to choose Priority frequency and vertically to set Priority gain. The readouts above the graph show the requested frequency and gain.

Choose **Bell** to shape a region around the selected frequency, **Low-Shelf** for the low side, or **High-Shelf** for the high side. Lowering the profile in a region asks for relatively more compression there; raising it asks for relatively less. Priority changes how compression is distributed across frequencies, so moving a shelf can also change the balance elsewhere.

**Tilt** changes the broad balance independently of the selected Priority shape. Turn it right toward positive values for **more low-frequency compression**, which can make the result brighter. Negative values favor more high-frequency compression.

The purple line is a **Priority/Tilt control profile**. It shows your settings; actual compression depends on the music and Threshold. It is not an output EQ curve or a gain-reduction meter. The graph displays **±18 dB** and clips the parts of the curve outside that view.

The bullseye is an editing handle. A shelf's corner and an independent Tilt setting can keep the curve from passing through it. The processing has a **55 Hz minimum corner frequency**: requested settings below 55 Hz retain that effective corner, while the handle still shows the requested frequency.

Turning **Priority Off** disables the shaped Priority band and grays its controls while retaining their settings. **Tilt remains active**, so the gray profile can still slope. **Spectrum remains independent** and continues to follow its own Off/Live/Freeze setting. The lower blue input and upper purple processed-output displays use spaced vertical bars with light three-band averaging to keep frequency detail visible. Freeze holds both traces; Off clears them. This visual averaging does not change the audio.

## Auto Gain and Quick Match

**Auto Gain** applies automatic makeup as Threshold moves deeper. Leave it on when you want help maintaining the general level while adjusting compression.

**Match**, also called **Quick Match**, makes a one-time adjustment to the Output control using the audio currently playing. Play a representative section, let the level settle, then press Match for a useful A/B comparison. Output stays at the new setting until you change it or press Match again.

Auto Gain and Match can be used together. After changing Threshold, Mix or the material, let the new sound settle before matching again. Match needs a useful active signal; it may make no adjustment during silence, with Bypass on, or at the dry Mix setting. Check the comparison by ear rather than treating either function as a guarantee of identical loudness.

## Touch gestures and meters

Both meters and gain faders use the same -60 to +12 dB scale. The colored
horizontal line marks 0 dB; the meter readings themselves are in dBFS.
Older saved gains above +12 dB load at +12 dB. Check gain automation after
upgrading: host automation stores normalized positions, whose dB mapping changes.

- Drag the **Threshold, Speed or Mix** knob face, number or unit vertically.
- Drag the graph **bullseye** left/right for frequency and up/down for Priority gain.
- Drag vertically in the **Input and Output gain/meter areas** to set gain; their readouts show the gain settings.
- Drag the **Tilt fader** horizontally; 0 dB is the center position.
- Tap the shape icons, Priority, Knee, Auto Gain, Bypass or Spectrum controls to change their settings.
- A purple outline shows the control selected for the data wheel. The graph selects Frequency; tap its Frequency or Priority gain readout to choose that wheel target. The outline stays behind the control so it does not block dragging.

Input is blue and Output is purple. Meter segments mark 1.5 dB steps. Near the top, the meters turn yellow from −6 dB, orange from −3 dB and red at 0 dB and above. The white cap follows the current level. **Live** updates the spectrum traces. **Freeze** holds the last traces and their analysis buffers while stopping FFT analysis. **Off** also stops FFT analysis, clears the traces and frees the analysis buffers, saving about 1.19 MiB per plugin instance. Turning Live on again creates fresh buffers and collects a new analysis window before drawing. Spectrum starts Off; these settings do not change the sound or switch off the dynamics engine.

## Q-Link assignments

The assignments retain the MPC's original parameter direction. On Q-Links and Knob FX, turning Threshold upward moves its value **toward 0 dB for less compression**. Use its numeric dB readout when comparing that movement with the touchscreen's clockwise-for-more dial.

In the plugin's **Screen mode**, the four groups are:

| Q-Link numbers | Assignments in number order |
|---|---|
| 13–16 | Speed, Knee, Threshold, Tilt |
| 9–12 | Mix, Auto Gain, unassigned, unassigned |
| 5–8 | Match, Priority shape, Priority On/Off, unassigned |
| 1–4 | Input, Output, unassigned, unassigned |

The retained **Program mode** assignments are:

| Q-Link numbers | Assignments in number order |
|---|---|
| 1–4 | Output, Threshold, Auto Gain, Speed |
| 5–8 | Knee, unassigned, Tilt, Mix |
| 9–12 | Unassigned, Priority shape, Priority On/Off, Bypass |
| 13–16 | Match, unassigned, unassigned, unassigned |

On **MPC Sample**, Knob FX maps the three knobs to Threshold, Speed and Tilt; SHIFT maps them to Output, Mix and Auto Gain. This mapping has not been verified on MPC Sample hardware.

## Starting presets

Use the MPC's preset/program selector to choose a starting point, then adjust it for your track.

| Preset | Threshold | Speed | Knee | Auto Gain | Mix |
|---|---|---|---|---|---|
| Full Reset | 0 dB | 10 ms | Soft | On | 100% |
| Gentle Control | −12 dB | 20 ms | Soft | On | 100% |
| Bus Focus | −24 dB | 10 ms | Soft | On | 75% |
| Fast Hard | −18 dB | 3 ms | Hard | On | 100% |

## Hardware scope

The owner accepted the latest optimized preview and native UI corrections on MPC XL running OS 3.11.0.12. The exact 1.2.0 release-package hardware test is not recorded. The older 1.0.0 hardware record covers audio, Priority Bell/shelf extremes and saved-project recall for that release only.
