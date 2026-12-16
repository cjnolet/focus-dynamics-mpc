# FreqHeads FOCUS Dynamics 0.5.1

Experimental spectral dynamics for standalone MPC. This version uses a causal, zero-added-latency engine informed by IDX LIVE Intelligent Dynamics Stereo. It contains no Waves plugin, captured reference audio or impulse table and does not require Waves at runtime.

Version 0.5.1 calibrates the first and last audio shelf boundaries against independent IDX LIVE measurements. The analysis filters and interior audio boundaries retain their existing settings. Full sonic matching remains incomplete; see repository docs/LIVE-ENDPOINT-CALIBRATION-0.5.1.md.

The MAIN and PRIORITY touchscreen pages and Q-Link mappings retain all existing controls. Threshold, Auto Gain, Output, Speed, Knee, Priority, Tilt, Mix, Priority Frequency, Priority Type, Priority On/Off, Bypass and momentary Quick Match preserve their IDs/order. UID FQsg, four programs and version-2/239-byte state remain unchanged.

The original 0.5.0 validation found that eight fresh active tests reduced mean relative waveform error by 42.4% versus 0.4.2 with only the old comparator's declared delay removed. Mean peak error fell 32.8%. All eight still fail strict identity. Four control/range streams pass strict checks. Output/Mix smooth without a signal queue, and the final guard clips to ±0.99 even in Bypass/Mix 0, matching the measured Live range case.

Quick Match changes Output for a level comparison. Ten full-wet tests below limiting match within 0.00137 dB after one click. Partial Mix and clipping remain limitations; exact IDX LIVE Quick Match action/window is unverified. Desktop spectrum graphs and Waves factory presets are not included.

Native/ARM32/ARM64 build validation and local host tests pass. The plugin reports and measures zero added signal latency in local core/native/VST3 tests; natural filter phase and dynamics timing still exist. Desktop CPU tests do not establish physical MPC performance. No hardware installation occurred.

MPC OS 3.10.1+ and Preferences→Enhancements (Beta)→Enable Enhancements and External Plugin Support are required. Copy `FreqHeads - VST - FOCUS Dynamics` to `VST2 Plugins` on the chosen drive. Test project save/reload and CPU on hardware before relying on it.

This effect can also run as MPC Sample Knob FX with firmware 1.4.0+, Custom Plug-In Support enabled in MIDI Config→Dev Enhancements (Beta), installed through microSD in SD Card Access mode. Its permanent three-knob/SHIFT mappings are in plugin.json.

The DSP implementation is original; existing SDK graphics/notices are retained. See repository docs/LOW-LATENCY-0.5.0.md and LIVE-INDEPENDENT-VALIDATION-0.5.0.md for methods and remaining differences.
