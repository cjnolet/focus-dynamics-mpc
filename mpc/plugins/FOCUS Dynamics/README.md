# FreqHeads FOCUS Dynamics 0.5.2

Experimental spectral dynamics for standalone MPC. This version uses a causal, zero-added-latency engine informed by IDX LIVE Intelligent Dynamics Stereo. It contains no Waves plugin, captured reference audio or impulse table and does not require Waves at runtime.

Version 0.5.2 makes a small global correction to Knee transitions. Ten fresh reference streams passed the fixed incremental acceptance gates: targeted mean waveform residual fell 1.1757%, while the overall reduction was smaller. Some metrics increased within bounds. These are waveform error measurements, not perceptual similarity. Full sonic matching remains incomplete; see repository docs/LIVE-KNEE-TUNING-0.5.2.md.

The MAIN and PRIORITY touchscreen pages and Q-Link mappings retain all existing controls. Threshold, Auto Gain, Output, Speed, Knee, Priority, Tilt, Mix, Priority Frequency, Priority Type, Priority On/Off, Bypass and momentary Quick Match preserve their IDs/order. UID FQsg, four programs and version-2/239-byte state remain unchanged.

The original 0.5.0 validation found that eight fresh active tests reduced mean relative waveform error by 42.4% versus 0.4.2 with only the old comparator's declared delay removed. Mean peak error fell 32.8%. All eight still fail strict identity. Four control/range streams pass strict checks. Output/Mix smooth without a signal queue, and the final guard clips to ±0.99 even in Bypass/Mix 0, matching the measured Live range case.

Quick Match changes Output for a level comparison. Ten full-wet tests below limiting match within 0.00137 dB after one click. Partial Mix and clipping remain limitations; exact IDX LIVE Quick Match action/window is unverified. Desktop spectrum graphs and Waves factory presets are not included.

Native/ARM32/ARM64 build validation and local host tests pass. The plugin reports and measures zero added signal latency in local core/native/VST3 tests; natural filter phase and dynamics timing still exist. Desktop CPU tests do not establish physical MPC performance. This 0.5.2 build has not been installed or tested on MPC hardware.

Native controls remain continuous. All ten local old/new native comparisons pass the same incremental sonic gates, but float parameter conversion can still produce large transient differences from the nominal-control core. One unchanged Soft case differs by 0.303 peak and still reaches 0.99 versus IDX's 0.2933. Actual native audio is bit-identical to the core at its exposed values. This sensitivity and full sonic matching remain unresolved.

MPC OS 3.10.1+ and Preferences→Enhancements (Beta)→Enable Enhancements and External Plugin Support are required. Copy `FreqHeads - VST - FOCUS Dynamics` to `VST2 Plugins` on the chosen drive. Test project save/reload and CPU on hardware before relying on it.

This effect can also run as MPC Sample Knob FX with firmware 1.4.0+, Custom Plug-In Support enabled in MIDI Config→Dev Enhancements (Beta), installed through microSD in SD Card Access mode. Its permanent three-knob/SHIFT mappings are in plugin.json.

The DSP implementation is original; existing SDK graphics/notices are retained. See repository docs/LOW-LATENCY-0.5.0.md and LIVE-INDEPENDENT-VALIDATION-0.5.0.md for methods and remaining differences.
