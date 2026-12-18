# W083 process-call partition audit

NUMERICAL_VARIATION_WITHIN_STRICT_ON_TWO_PROGRAMS.

The patched host128 replay matched the complete original96k automation uint32-exact before six once-only new configurations. No reference loads were performed by this worker. All original event frames and prepare maximum128 were retained.

| Original program | Rate | Partition | Different channel samples | RR vs128 | Peak error vs128 | API unchanged |
|---|---:|---|---:|---:|---:|---|
| w037-steady-side-r048000-hard-s001-probe | 48000 | [1] | 1916 | 1.14708534008e-05 | 1.42911449075e-06 | True |
| w037-steady-side-r048000-hard-s001-probe | 48000 | [37] | 1802 | 1.08470467604e-05 | 1.41095370054e-06 | True |
| w037-steady-side-r048000-hard-s001-probe | 48000 | [1, 37, 128, 7, 64, 3, 89, 16, 127] | 1888 | 1.15264855563e-05 | 1.42445787787e-06 | True |
| fresh-bootstrap-03-r096000 | 96000 | [1] | 20296 | 6.00582764094e-06 | 2.36183404922e-05 | True |
| fresh-bootstrap-03-r096000 | 96000 | [37] | 20487 | 6.20214625425e-06 | 2.92286276817e-05 | True |
| fresh-bootstrap-03-r096000 | 96000 | [1, 37, 128, 7, 64, 3, 89, 16, 127] | 19229 | 4.33115019907e-06 | 2.221763134e-05 | True |

All original windows strict vs128: True. Original strict FOCUS/reference window losses caused by changing reference partition: 0. Nonzero onset shifts relative to128: 0 (thresholds0,1e-9,1e-8 retained separately in RESULT.json). API before/after/final is reported separately from signal onset and causal filter/envelope phase.

Engineering: eight FOCUS streams /627,321 process calls; all six varied-partition outputs bit-identical to their128 stream. A synthetic causal128-frame delay is detected; a causal shape change retaining onset is not classified as added signal delay. Invalid partition schemas and wrong normalized readbacks are rejected. The host source/preprocessed-own-main proof preserves create/config/prepare maximum128 and changes only process partition selection plus scalar schedule metadata.

All raw frames and every original named window were scored, retaining exact bit counts and ABS/RR/peak/strict1e-4 plus original FOCUS/reference errors. No sample alignment, resampling, gain/time/phase fitting, extra reset/priming, inserted delay or FIFO was used. ROOT-READY-REQUEST.json, PLAN-FREEZE.json and HOST-BUILD.json pin source, binary, configuration, originals and controls before outputs. CACHED-CROSSCHECK.json independently reproduces full metrics and onset from saved root references.

Coverage is two existing cached input/control programs and six new configurations, with no independent new inputs. The outcome identifies only the tested contract; it is not full input-domain invariance, hidden architecture, native387/ARM/state/UI/device/CPU/listening/hardware-roundtrip or sonic-identity acceptance. No DSP candidate or production/device source changes. No candidate audio retained.
