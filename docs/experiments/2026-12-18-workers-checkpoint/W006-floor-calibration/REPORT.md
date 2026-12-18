# W006: global neutrality-floor calibration

**Rejected: no useful reserved improvement.** One calibration experiment evaluated a shared floor exponent in `minimumGain = thresholdAmplitude^p`, with `p` bounded to `[1,16]`. The selected exponent was `7.943278028732586` instead of the current `8`. Its training improvement was negligible, and every one of the 21 reserved output streams was bit-exact to the accepted current-main baseline. Retain the current floor expression.

The baseline is main `24b2344c79671a05df915f083f3846def5ed91bc`, including accepted E056 shelf SHA `72bd14d7ca2ac688b800ce3a064942e3bf554b2ec4397d6f7405cc72d9c3654d`. Old pre-fix prediction fields were not used.

## Frozen experiment

`PLAN-FREEZE.json` fixed one global parameter, four training cases, the objective, optimizer budget, reserved partition and acceptance rules before training outputs. Training cases were selected from input/control metadata and contain genuine Threshold changes. The unchanged 20 ms Threshold amplitude smoother supplies the floor input. No other DSP law, wrapper, control clock or topology changed.

The budget was exactly 24 evaluations: baseline `p=8`, both bounds, and 21 golden-section interior evaluations. Every trial compiled its actual constant-expression header and library. The baseline retained its original multiplication arithmetic. `CANDIDATE-FREEZE.json` pinned the exact selected trial source/library before reserved renders; no fallback was used.

| Training result | Mean full-waveform MSE |
| --- | ---: |
| Original `p=8` | 2.488580608534564e-6 |
| Selected `p=7.943278028732586` | 2.4885801429939736e-6 |
| Lower bound `p=1` | 7.175361976314272e-6 |
| Upper bound `p=16` | 2.4901629261443415e-6 |

The selected training reduction is about **0.0000187%**. The frozen wide-range identifiability check passed because the lower bound is worse; the nearly flat minimum does not precisely identify an exponent.

## Reserved outcome

The fixed panel covered 21 full streams, 827 original named records and two supplemental prefix aliases. It included seven reserved heavy/Hard-fast targets and guards for cold starts, control changes, Priority/Tilt, Speed, Knee, Bypass, Output, Mix and the already-fixed q2 case. Each stream used a fresh core, original 128-frame calls shortened only at original boundaries, and original full/named windows. No gain, alignment, phase, time, priming, resampling or clipped-sample fitting was used.

| Full-stream mean error | Baseline | Candidate |
| --- | ---: | ---: |
| Seven target absolute RMS | 0.09545843167198716 | 0.09545843167198716 |
| Seven target relative RMS | 0.2820253210505887 | 0.2820253210505887 |
| Seven target peak error | 1.2351844374622618 | 1.2351844374622618 |
| All 21 absolute RMS | 0.03359791085410077 | 0.03359791085410077 |
| All 21 relative RMS | 0.13152521357562388 | 0.13152521357562388 |
| All 21 peak error | 0.4376213562541774 | 0.4376213562541774 |

There were zero strict losses, material regressions, unexpected clipping-count increases or nonfinite cases. The required 1% target reductions in both absolute and relative RMS failed. The frozen conditional all-248 extension therefore **did not run**.

The offline independent reducer in `audit.py` reproduced the decisions and arithmetic from retained scalar case records. It also hashed the accepted cached baseline arrays casewise and verified **21/21 raw output SHA256 matches**. The unchanged metrics therefore reflect bit-exact reserved outputs, not merely rounded or equal averages. All 24 trial source/library pins and the plan, candidate and execution freezes remained valid.

## Engineering and limits

All eight executables passed: a dedicated contract test and the three original Live tests, each normally and with AddressSanitizer plus UndefinedBehaviorSanitizer. Each contract build processed 466,774 channel samples across 8/44.1/48/88.2/96/192 kHz, with six block-partition comparisons, six reset/fresh comparisons, six exact Threshold-zero checks, six neutral onset/API-zero checks and zero nonfinite samples. For amplitude in `[0,1]` and exponent in `[1,16]`, the floor remains in `[0,1]`; amplitude one produces unity exactly. No state, allocation or audio FIFO was added, and all reserved API latency readbacks were zero.

This is a rejected development calibration using already-seen cached references. It provides no new fresh-reference, 387-parameter native, ARM, device CPU, listening or audible-identity acceptance. No production, Git, device, reference-plugin or other-worker files were changed. Candidate audio was discarded casewise; only source, binaries, logs, hashes and scalar evidence remain. The 24 parameter evaluations count as **one worker experiment**.

The result removes this particular isolated floor calibration from the useful candidates; the leading heavy/fast discrepancies remain unresolved. The parent retains ownership of fresh/native acceptance and further model research.
