# W007: Bypass Mix product and gain clock

Rejected for promotion. One globally defined causal candidate reduced the five48k mechanism programs' mean absolute RMS error by91.91% and relative RMS error by93.05%, but caused six material named-window regressions in one rapid Output-history leave segment. No strict record was lost and no unexpected clipping count increased. Aggregate improvement does not override that failure.

The exact candidate uses the ordinary20ms Mix state m targeting zero whileBypassed and requestedMix whileactive. It uses m² as the effective audio blend whileBypassed and m whileactive. Final linear gain is held whileBypassed. No state, fitted constant, audio delay, FIFO or allocation was added. The square produces the observed10ms settled fade because squaring a20ms exponential doubles its decay rate. It also explains why enteringBypass at partialMix p immediately gives p², and why rapid reversals differ from a single10ms blend state.

| Program,48k | Baseline RR | Candidate RR |
| --- | ---: | ---: |
| m17 | 0.00830268575 | 6.9103271e-07 |
| m63 | 0.0115925792 | 1.48215789e-06 |
| m100 | 0.00494898519 | 1.93821596e-06 |
| mix-history | 0.00677663055 | 1.19918106e-06 |
| output-history | 0.0224356958 | 0.00375098923 |

The four constant/Mix-history examples become very close. The Output-history example reveals that freezing gain throughoutBypass is incomplete. Segment05 follows a shortBypass and a priorOutput edit; its complete-segment RR grows .005414→.030596, with five additional aliases reporting the same physical failure. The gate stopped the experiment before96k reference samples were loaded. The reserved rate remains untouched. No after-failure fallback or reduced candidate was tested.

All three existing core/control/stability tests pass normally and under ASan+UBSan. All five candidate streams are bit-exact under1/37/128 frame partitions, report zero latency and remain finite. These engineering results do not cure the scientific rejection. Current-main19/248, native387, ARM, UI/state, new independent reference, listening and hardware coverage were not run.

PLAN-FREEZE.json preceded all trajectory inspection. diagnose.py and TRAINING-TRAJECTORY.json contain only48k scalar trajectories and fixed exponential-recurrence diagnostics; no gain/time/phase fitting occurred. CANDIDATE-FREEZE.json preceded candidate waveform evaluation. Scalar per-program/full/named metrics and output hashes are in oracle-r048000. Original input/reference media remain read-only and no candidate audio arrays were saved. All frozen source remains in this lane; production and Git were untouched.

The public host resends all12 controls at each event. AlreadyBypassed no-op segments are exactdry, but this alone does not exclude same-value setter effects on hidden clocks. NEXT-GAIN-CLOCK-ORACLE-PROPOSAL.json requests ten root-only streams: eight rate/duration probes and two changed-only reproductions of the existingOutput-history programs. They distinguish immediatefreeze, continue-until-inactive, enter-snapshot/leave-restore and continuouslyrunning gain clocks. SEGMENT05-SOURCE-INDEPENDENT-DESCRIPTORS.json supplies exact raw floatbits and y/x scalars without model inversion. The proposal is unexecuted and grants no plugin-load authority.
