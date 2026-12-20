# Focus — single-page MPC UI

The single-page UI originated in the 0.5.4/0.5.5 lineage. Its historical Knee-only integration results are recorded in [SONIC-UI-0.5.5.md](SONIC-UI-0.5.5.md); that document does not describe the current DSP checkpoint. The release source includes the [H100 checkpoint and opt-in desktop I100 experiment](I100-BUILDABLE-INTEGRATION.md). Sonic identity across all controls, hosts and lifecycle paths has not been established.

![Single-page Focus MPC preview](../mpc-skin/previews/mpc-one-page.png)

The preview is rendered from the actual skin assets with native-plugin meter, curve and spectrum values while processing generated tones. It is not a screenshot from MPC hardware.

## Current Priority line

The purple line now follows the raw Priority/Tilt profile identified in controlled IDX Live editor captures. Bell, shelf and Tilt changes use the 34-point profile interpolated in dB over log frequency, with no artificial handle anchor or shared detector-normalization shift. Values outside the +/-18 dB graph viewport select transparent frames and explicit visibility guards. Opaque background crops restore the plot gutters after the curve and before the bullseye. Below the first raw sample near 49 Hz, the same stage response continues analytically instead of holding a false flat segment. This extra interval is inferred, while the previously qualified sampled path above it is unchanged. The existing frequency chart and touch mappings remain unchanged.

Left dB ticks are baked into the background, replacing the opaque custom-axis component that covered the earlier labels. The extra right-hand dB scale and both upper graph captions are removed; the main Priority gain readout remains. The image above predates these changes. [Reference evidence, validation and limits](MPC-IDX-PRIORITY-LINE.md).

## Readability update

Version 0.5.4 adds a full-face vertical drag surface to Threshold, Speed and Mix, above their numeric and unit labels. Dragging the face, number or unit edits the same existing parameter. UI0.5.4 is installed on the MPC XL and its app has been restarted; the user confirmed that the knob gestures work.

The 0.5.2 layout improved label legibility on the MPC screen. Version 0.5.3 retains the large captions and brighter text, enlarges Threshold to 128 px and Speed/Mix to 112 px, and puts each value and unit on its knob face. Threshold uses a 32 px numeric readout and 20 px dB text; Speed and Mix use 26 px values and 18 px units. Purple outer rings and light indices show knob positions without crossing the readouts. The Tilt wheel is raised 4 px, and the larger FreqHeads logo is centered vertically by its visible artwork. The logo source is untouched; transparent margins are omitted only during UI composition. Audio processing and parameter IDs are unchanged.

## Layout and interaction

All touchscreen controls fit on the Focus page. The header, graph toolbar and graph have separate rows. Frequency and Priority values sit close to their captions; Off/Live/Freeze remain visible without a Spectra caption. Threshold and Tilt share the screen centerline. The 128 px Threshold knob is the main control; the mirrored 112 px Speed and Mix knobs have Knee and Auto Gain below them. Captions sit above all three knobs, and numeric values and units are stacked on their faces. Speed and Mix are centered over their full switch-and-label rows; the two column centers mirror each other about the screen center. The Tilt wheel sits 4 px above the lower switch centerline. It is 36 px high, with a rounded metal surface, perspective grip ridges and a purple index. Its separate Tilt caption uses the same font as Threshold; a 16 px gap separates the caption from its dB readout, and an 8 px gap separates the text row from the wheel. Switch captions sit 12 px from their controls.

- Input and Output have blue and purple stereo meters, matching the corresponding spectral bars. Drag the gain handle directly on either meter vertically; the precise gain readout is below it. Each strip has one shared −60…+24 dB scale. Meter bars and the gain handle use the same vertical mapping, so equal readings align, including the shared 0 dB line. Meter readings retain their existing −60…+6 dBFS range; gain retains −30…+24 dB and its precise numeric readout. The visual frames do not quantize the actual gain.
- Knee (Hard/Soft), Auto Gain (Off/On), and Priority (Off/On) are compact switches. Their current state is printed inside the switch; tap to alternate states.
- Tilt is a horizontal knurled wheel, with low-pass and high-pass curve icons at its ends. These icons indicate tilt direction; the control remains a spectral tilt, not a separate low-pass or high-pass filter.
- Low-shelf, bell and high-shelf Priority Shape buttons sit beside Priority On/Off in the header. Bypass is immediately to the right; Match is at the left of the header. With Priority On, drag the graph point to change its frequency and gain. When Priority is Off, the curve and bullseye turn gray, the graph ignores touches, and the three shape buttons are gray and read-only. Off/Live/Freeze remain available independently of Priority.
- Speed and Mix use rotary knobs. Bypass, Match and Spectra Off/Live/Freeze remain visible. Spectra defaults to Off; Off hides and clears the bars; Freeze holds the last published traces.

Four Q-Link groups provide Speed/Knee/Threshold/Tilt; Mix/Auto Gain; Priority Shape/On-Off/Match; and Input/Output. Bypass and Spectra have visible touch buttons; Priority frequency/gain use the graph.

## Audio and compatibility

Input trim is the only new audio control. It defaults to unity, smooths in amplitude over 20 ms, and is bypassed with the processor. The input meters show post-trim audio; output meters show final output. The existing Output parameter controls the output handle. The display analyzer adds no signal delay.

The first 13 core audio/action parameter IDs and their order remain unchanged. Display IDs from the existing UI lineage are preserved through index 383. Input gain (`input_gain`) is appended at 384, followed by display-only input meters (`in_l`, `in_r`) at 385/386: 387 parameters in total. UID `FQsg`, FreqHeads manufacturer, four programs and state version 2 are retained. Ordinary/default state chunks contain 8944 bytes; optional control-history and Output extensions can produce longer chunks. Persistent controls are checked separately from live monitor readings, which change while audio runs.

The current native/core audit passes 96 bit-exact comparisons at 44.1/48/96 kHz, including fixed and irregular blocks, in-place processing, reset and state events. This does not assert identity with Waves IDX. The inherited core's bypass transition and final ±0.99 guard remain in effect.

## Build and verification

Generate the artwork using `mpc-skin/scripts/build_onepage_skin.py --sdk <SDK>`. `mpc-skin/scripts/build_mpc_skin.py` delegates to the same generator. The checked-in native skin retains the MPC format's intentional duplicate keys; do not rewrite TUI.json with a generic JSON serializer.

Build all SDK targets and run the meter-aware simulator adapter (`scripts/validate_mpc_host.py`), native automation checks, adapter tests and `mpc-skin/tests/test_onepage_skin.py`. The simulator adapter excludes only known non-automatable live monitor values from state equality checks; persistent controls, including Input and Spectrum Mode, remain checked.

UI0.5.4 was installed on the MPC XL on 2026-12-17; all 53 runtime files were read back and byte-verified, and the user confirmed that knob dragging works. A later H100 0.5.5 preview was installed and auditioned, followed by a control-display preview. The first corrected Priority-profile preview was installed, its 54 runtime files read back and verified, and the app restarted with owner approval. The owner then reported a flat low-Bell tail and purple-curve overflow at extreme shelf gains. The follow-up source addresses these with a low-frequency continuation and stronger clipping guards; it has now been installed with fresh owner approval, all 56 runtime files read back exactly, and the app restarted. The owner accepted the follow-up hardware UI and requested release 1.0.0. The desktop VST3 editor has not been redesigned. Versioned release validation is recorded separately.
