# Focus Dynamics MPC skin

The native skin has two 1280 x 628 pages. These images are offline renders of the skin definition and its control assets, not captures from MPC hardware. Meter bars are illustrated at -12 and -18 dBFS.

![Dynamics page](images/mpc-main.png)

MAIN uses large Threshold and Speed knobs, vertical Output and Mix faders, a stereo output meter, segmented Knee/Auto Gain/Bypass controls, and Quick Match. Related controls share row-based Q-Link groups.

![Priority page](images/mpc-priority.png)

PRIORITY uses the XY view to edit frequency horizontally (20 Hz to 20 kHz) and gain vertically (-18 to +18 dB). Its frequency and gain readouts are non-interactive; there are no duplicate knobs or Q-Link assignments for these values. Tilt, band shape and on/off remain separate controls. Parameter IDs and stored values are unchanged.

Both pages use the original standalone `assets/freqheads-logo.png`, copied from the user-provided file without edits. The header preserves its aspect ratio. No FATSTACK artwork is included.

## Regeneration

With a separate fresh SDK-generated skin directory:
```sh
python tools/build_mpc_skin.py --sdk "$MPC_SDK_DIR" --base-skins /path/to/generated/skins --out 'mpc/plugins/FOCUS Dynamics/skins'
```

The previous `tools/build_priority_ui.py` command remains a compatible entry point. The generator also supports refreshing the existing skin in place. It preserves the duplicate JSON keys required by native overlays. The optional JUCE renderer can reproduce the previews:
```sh
cmake -S . -B build -DFOCUS_BUILD_PLUGIN=ON -DFOCUS_BUILD_SKIN_PREVIEW=ON -DFOCUS_JUCE_SOURCE_DIR=/path/to/JUCE
cmake --build build --target FocusSkinPreview
# Run the built FocusSkinPreview executable with: SKIN_DIR PARAMS_JSON OUTPUT_DIR
```

SDK validation checks image references, parameter handles and Q-Link rectangles. Touch orientation, feel and parameter refresh still require validation on physical MPC hardware.

The stereo output meters are driven by appended non-automatable `out_l` and `out_r` monitor parameters (indices 13 and 14). Existing control indices and IDs are preserved. Peaks are measured after output processing with a 24 dB/second fall; host refresh notifications run on a worker thread at approximately 30 Hz, outside the audio callback. Skin changes do not alter the audio signal.

For host state checks, `tools/validate_mpc_host.py --sdk "$MPC_SDK_DIR" --plugin /path/to/native/focus-dynamics.dylib` excludes only the two live, non-automatable output monitors from persistent-control equality. It uses a temporary copy of the SDK simulator; all thirteen existing controls retain their round-trip checks. The MPC adapter test additionally verifies stereo meter values, fall time, non-automatable metadata and asynchronous host notifications.
