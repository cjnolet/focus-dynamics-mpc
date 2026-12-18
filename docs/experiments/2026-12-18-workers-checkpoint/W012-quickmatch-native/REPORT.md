# W012: exact W008 actual387-native Quick Match integration

**WORKFLOW_OR_ENGINEERING_GATE_FAILURE**. This is local native workflow/engineering coverage; no IDX-button or audible identity acceptance. No source model/wrapper edits, production/Git/device changes or new reference loads.

Exact W008 eight DSP headers were paired with current-main24b2344's unchanged387-parameter MPC wrapper. The source-only private tree copied no SDK, skins or audio. FQsg/FreqHeads/version505,387 ordered IDs,15 persistent controls,4 programs and names,statev2/8944 bytes and zero API/neutral-impulse onset are verified at44.1/48/96kHz.

The pre-frozen75 procedural cases contain48 stationary runs (24 paired fixed/out-of-place and irregular/in-place streams),12 strong-limiting diagnostics,12 requested Mix0/Bypass guards and3 silence guards. All use3 actual button clicks at5/7/9s,128-frame trigger blocks and original declared1s measurement windows. Audio lives in512-frame scratch buffers; no audio files or corpus were retained. Each case also restores all15 persistent controls and compares state-load and mains-resume reset processing.

Measured native/core comparisons: 103,608,300 channel samples; maximum absolute error 0; mismatched samples 0. All225 click Output targets are checked through the SDK's actual normalized/plain roundtrip. Stationary first/third0.1dB passes: 96/96; maximum error 0.00181902687dB. Full per-click results include the strong-limiting diagnostics without clipped-sample omission in native.stdout.json.

Output notification gate: 48/48 changed clicks failed. Actual audioMasterAutomate index0 callbacks in all225 click windows: 0; button callbacks: 0. Background display callbacks: 225; no effIdle calls. The unchanged wrapper sets Output and clears Quick Match in process(), but does not notifyHostParameterChanged(Output) or the button. Other callback activity does not establish an Output notification. This measured workflow failure is not waived by waveform or control parity.

Gates:

- exact_75_cases_225_clicks: PASS
- metadata: PASS
- native_core_audio_bitexact: PASS
- clicked_output_core_parity: PASS
- only_output_changes_and_button_clears: PASS
- state_and_reset: PASS
- latency_zero: PASS
- all_stationary_first_third_within_0p1_db: PASS
- fixed_variable_inplace_parity: PASS
- requested_mix0_bypass_silence_guards: PASS
- output_host_notifications: FAIL

No fallback, wrapper repair or new DSP candidate was attempted. Root can use native_quickmatch.cpp plus prepare.py/freeze_and_run.py as the native build/probe helper. PLAN-FREEZE pins exact source, build, cases, equations and gates before outputs; SOURCE-FREEZE/BUILD/EXECUTION record identity and commands. Fresh IDX button behavior, ARM/hardware CPU, listening and device UI remain untested. W008's separately sealed unused-button248 evidence was not rerun.
