# Native Input trim and Bypass: pass

The unchanged main `14090be` native505 wrapper matches the explicitly calculated Input stage feeding its unchanged core **bit for bit on all180 cases**. Maximum peak error and relative RMS are both0. This is a local engineering check of the extra MPC Input control; it does not establish IDX Input-trim behavior or sonic identity.

The source-derived calculation uses the actual exposed SDK values. Its amplitude state starts at1 and updates before each sample with `a += (target-a)*(1-exp(-1/(.020*rate)))`. The target is `10^(safeDb/20)`; values within `54*float_epsilon` of zero snap to0dB. Bypass chooses input gain1 while the hidden smoother continues advancing. The shared core retains its separate Bypass wet-blend smoothing. No gain, phase, window or timing fit was used.

| Check | Result |
| --- | --- |
| Explicit trim plus unchanged core versus actual native | 180/180 bit exact;4,514,400 primary channel samples |
| Fixed37, irregular, in-place and reset versus raw128 | 720/720 bit exact |
| Static Bypass versus raw dry input | 72/72 bit exact |
| Actual SDK values inside the zero-snap band | 48/48 cases leave trimmed samples bit exact |
| Old504→505 and505→old504 saved-state restoration | 12/12 target-own-baseline streams bit exact |
| Stereo and SIDE first onset | Frame17 in input, trimmed input, native and core for every case |
| Reported native/core audio latency | 0samples throughout |
| Raw state validation | 2,352 saved chunks independently reparsed |

The180 cases comprise144 combinations of44.1/48/96kHz, tone/seeded-noise/impulse, −12/0/+6dB or −12→+6dB Input, Bypass0/1 and Mix35/100;24 near-zero cases; and12 simultaneous trim/Bypass transitions. Each stream lasts200ms, with transitions at80ms+37samples. Five native modes produce900 primary renders; six old-version baselines and12 restores bring total native renders to918. The irregular pattern is1/37/511/64/257/128frames, shortened at frozen event boundaries. Reset tests warm the instance and then reset before replay.

All387 ordered IDs,15 persistent controls, four named programs, version2/8,944-byte state, UID`FQsg`, FreqHeads and native version505 remain intact. All484 pre-output pins,5,646 saved-output pins and273 live-main source paths verify unchanged. No production/SDK source, hardware or installed plugin was changed. No reference plugin was loaded. No skill was applied and no ARM/device CPU claim is made.

A reporting-only correction is retained openly: the frozen runner's `zero_snap_cases=132` counted all single-segment cases because an empty subset passed `all()`. The independently checked count is48 actual snapped cases. The original runner, original `RUN.json` and all audio remain unchanged; [the correction record](REPORTING-CORRECTION-FREEZE.json) and [scalar results](SCALAR-RESULTS.json) give the corrected definition. No test gate or waveform changed.

[Plan](PLAN-FREEZE.json), [source/module manifest](SOURCE-MODULE-MANIFEST.json), native host (`native_host.cpp`; local artifact omitted), explicit trim equation (`explicit_trim.cpp`; local artifact omitted), runner (`run.py`; local artifact omitted), [saved-output audit](FINAL-AUDIT.json) and final pins (`FINAL-PINS.json`; local artifact omitted) retain reproducible local evidence. Dense audio, modules, raw chunks and private paths stay local.
