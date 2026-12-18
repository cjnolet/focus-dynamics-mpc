# W021: literal wet-target latch and detector-pause interaction

Rejected for development promotion. One globally frozen candidate is the literal union of exact W013 and W019: hold sanitized wet Parameters during requested Bypass and pause the entire analysis/envelope/bandGain loop. Exact W010 combined gain-target latch and squared bypass Mix remain. Audio shelves, gain and meter clocks continue; Threshold/Knee states and Speed/curve setters use held W013 Parameters. No custom constants, variants, reset, case selector, audio-filter pause, FIFO, staging or added latency were introduced. The source differs from W013 by the single exact W019 loop guard.

All18 seen neutral oracle01+04 programs and 1118 full/named records were retained. Oracle01 meanABS 0.000268569432211 -> 7.38815519819e-08; meanRR 0.010815201682 -> 2.88049754364e-06. Its >=1percent ABS/RR useful gate is True. Oracle01 regression gate True; oracle04 regression gate True. Oracle04 meanRR 0.0326818697438 -> 5.9673388993e-06. All36 block1/37-versus128 comparisons pass: True.

Canonical coverage 19 streams; full248 False. Panel regression gate False; strict losses 0; material records 1; clipping-count increases 2. Material failures:

- fresh-knee09-limiting-mixed-guard-r96000 / control-3-post20ms [184992, 186912]: RR 0.316214106803 -> 0.374364844582; peak 0.469323500991 -> 0.645928010345.

Clipping failures (two thresholds are reporting conventions of the same waveform):

- fresh-knee09-limiting-mixed-guard-r96000 threshold 0.989999: 4292 -> 4303 channel samples.
- fresh-knee09-limiting-mixed-guard-r96000 threshold 0.99: 4292 -> 4303 channel samples.

The strong-limiting control-3-post20ms frames184992..186912 guard is LEAVE Bypass, with simultaneous Output/Auto/Mix/other control edits; requested Bypass spans128352..184992. Every original alias/window and the rejected W010/W013/W019 parent evidence remain. Mean improvements do not override individual gates, and no fallback or model variant was tried.

All10 engineering executables normal/ASan+UBSan pass: True. The exact W013 latch test and union internal-state test cover cached wet Parameters, analysis/energy/bandGain hold, audio filters and held-target control/gain clocks continuing, initially bypassed state, resume first active sample, blocks1/37/128/511, reset/fresh identity, zero-block nonmutation, finite output, allocations0 and APIlatency0. Existing core/controls/stability pass normally and sanitized. All25 nonBypass canonical/procedural comparisons (6896590 channel samples) are bitexact E056: True.

The exact model/source/patch/library/gates were frozen before scientific outputs; W018/05 new references were not read. Original raw128 full waveforms and windows were scored without alignment, fitted gain/time/phase, masking, resampling, resets/priming or clipped-sample omission. Only scalar JSON, hashes, source and private executables remain; candidate audio was discarded casewise. No new Waves/reference load, Git/device/production edit, native387/ARM/UI/state/hardware/listening acceptance or vendor-architecture/sonic-identity claim. See RESULT.json and FINAL-PINS.json.
