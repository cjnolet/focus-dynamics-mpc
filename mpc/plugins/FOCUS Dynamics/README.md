# FreqHeads FOCUS Dynamics 0.5.5 — standalone MPC

Experimental spectral dynamics for standalone MPC, using the 0.5.0 causal filter geometry plus a verified fractional-Knee transition correction and stationary-burst repair informed by IDX LIVE Intelligent Dynamics Stereo. It contains no Waves plugin, captured reference audio or impulse table and does not require Waves at runtime. Exact sonic identity with IDX has not been achieved.

Version 0.5.5 retains the 0.5.4 touch update, which makes the complete Threshold, Speed and Mix knob faces draggable, including their numbers and units. Drag vertically from any part of a knob face.

The 0.5.3 layout enlarges Threshold to 128 px and Speed/Mix to 112 px, with each value and unit on its knob face. It also raises the Tilt wheel 4 px and enlarges and vertically centers the FreqHeads logo. Audio processing and parameter IDs are unchanged.

All touchscreen controls fit on one FOCUS page. Captions sit above the knobs; purple outer rings and light indices show their positions. Threshold is centered above Tilt, with Speed and Mix mirrored at the sides, each centered over its full Knee or Auto Gain switch-and-label row. The Tilt wheel has a rounded metal surface, purple index, separate caption matching Threshold, and a 36 px profile with an 8 px text-to-wheel gap. Bypass sits next to Priority; Match sits at the left of the header. Switches print their current state. Blue Input and purple Output stereo meters match the spectral colors. Drag each gain handle directly on its meter; read the exact gain below it. Each strip uses one shared −60…+24 dB scale, with meter bars and handles aligned to the same markings. Both default handles align with 0 dB. Meter readings retain −60…+6 dBFS; Input/Output gain retains −30…+24 dB. Visual frames do not quantize actual gain.

Threshold, Speed and Mix use rotary knobs. Auto Gain displays On or Off inside its switch. Knee, Auto Gain and Priority On/Off use compact switches. Tilt uses a horizontal knurled wheel with low-pass/high-pass curve icons indicating tilt direction. These icons do not add separate filters. Priority Shape buttons (low shelf, bell, high shelf) sit beside Priority On/Off in the header. The button labelled Match sits on the left of the header; Bypass sits immediately to the right of Priority. Drag the graph point for Priority frequency and gain. Spectra Off/Live/Freeze and Bypass remain on the same page.

Q-Link groups: Speed/Knee/Threshold/Tilt; Mix/Auto Gain; Priority Shape/On-Off/Match; Input/Output. Remaining functions use visible touch buttons or the graph.

Input trim defaults to 0 dB, smooths over 20 ms and is bypassed with the processor. Input meters show post-trim audio and Output meters show final output. The accepted fractional-Knee correction changes one DSP header and retains zero added fixed signal latency. At unity Input, local native/core comparisons remain bit-identical at the exposed controls. The inherited bypass crossfade and final ±0.99 guard still apply. The display analyzer defaults to Off.

UID FQsg, four programs, existing audio parameter IDs/order and state version 2 remain unchanged. Existing UI lineage IDs through 383 are retained. Input gain is appended at 384 and two input meter readings at 385/386 (387 parameters total). State chunks are now 8944 bytes; persistent controls restore independently of changing live monitor readings. Hardware project migration remains untested.

Match adjusts Output for level comparison; partial Mix, clipping and the exact IDX action/window remain matching limitations. Alternative shelf endpoints and the rejected analytic fractional-Speed law remain excluded. The stationary-burst repair preserves the original shelf geometry; see docs/LIVE-STABILITY-100-EXPERIMENTS.md in the repository for its scope and retained diagnostic failures. Desktop VST3 UI is unchanged.

Native, ARM32 and ARM64 builds and local validation are provided. This UI preview has not been installed on hardware. Test touchscreen dragging, Q-Links, project save/reload and CPU on the MPC before relying on it.

MPC OS 3.10.1+ and Preferences → Enhancements (Beta) → Enable Enhancements and External Plugin Support are required. Copy `FreqHeads - VST - FOCUS Dynamics` into `VST2 Plugins` on the chosen drive.

This effect also supports MPC Sample Knob FX with firmware 1.4.0+ and Custom Plug-In Support enabled in MIDI Config → Dev Enhancements (Beta), installed through microSD in SD Card Access mode. MPC Sample uses the permanent three-knob/SHIFT mapping in plugin.json rather than this touchscreen skin.

Original DSP and FOCUS UI artwork; existing SDK notices are retained. The FreqHeads logo was provided by the user. No Waves artwork is included. See repository docs/UI-ONEPAGE.md for layout, compatibility and verification details.
