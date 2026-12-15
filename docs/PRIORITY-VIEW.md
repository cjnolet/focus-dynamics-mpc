# Interactive priority view

The desktop editor now has an interactive priority-curve display. Drag horizontally to select 20 Hz–20 kHz on a logarithmic axis, and vertically to select -18 to +18 dB. Up is boost; down is attenuation. The handle edits the existing `priority_freq` and `priority` parameters, so the graph, numeric controls, automation and saved settings share the same values. Double-click resets the selection to 1 kHz / 0 dB. Dragging beyond the graph clamps to the permitted range, and edits use host begin/end automation gestures.

The curve previews the existing bell/low-shelf/high-shelf priority shape and tilt. It is grey while Priority is off. This shows the priority threshold curve that steers the dynamics; it is not a static EQ response or a live audio spectrum.

The MPC PRIORITY page has a native XY touch pad with logarithmic frequency and bipolar gain axes, a position handle, and the original numerical controls below it. It uses the SDK's documented XYPad widget and existing parameter indices (8 for frequency, 5 for gain). Numeric controls and Q-Links remain available. The native build and skin validation pass; physical MPC touch direction, positioning, and refresh still require a device test because the SDK marks XYPad as less tested. MPC Sample has no touchscreen view.

## Checks

Desktop mouse-event checks cover both frequency/gain extremes, out-of-bounds dragging, signed boost and attenuation, reset, balanced automation gestures, and shared parameter state. The test also captures graph previews. Enable it with:

```sh
cmake -S . -B build -DFOCUS_BUILD_PLUGIN=ON -DFOCUS_BUILD_UI_TESTS=ON -DFOCUS_JUCE_SOURCE_DIR=/path/to/JUCE
cmake --build build --target FocusPriorityViewTest FocusDynamics_VST3
ctest --test-dir build -R focus_priority_view --output-on-failure
```

The new MPC `skins/` folder takes precedence over `ui.json` in the SDK build. To regenerate the custom skin after changing the base control layout, first generate a fresh base skin with the SDK's `gen_ui.py`, then run:

```sh
python tools/build_priority_ui.py --sdk /path/to/mpc-plugin-builder-sdk --base-skins /path/to/fresh/base/skins
```

The generator retains duplicate JSON keys required by the SDK's overlay format and preserves the existing Q-Link assignments. The native pad does not draw the dynamic response curve available in the desktop editor; it visualizes the selected frequency and signed priority gain.
