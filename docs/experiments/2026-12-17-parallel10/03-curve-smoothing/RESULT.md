# Experiment03: both curve-smoothing arms rejected

Exactly two first-target-preloaded global20ms curve arms were frozen and tested on currentmain14090/58c4, preserving installed050 audio geometry. Only private curve state/target/update code changes. No reference queries or production edits.

| Arm | Fixed26 meanABS | Reduction | Strict losses | Material records | Ceiling cases |
| --- | ---: | ---: | ---: | ---: | ---: |
| curve-amp20 | 0.000800108175089 | 59.178% | 4 | 57 | 1 |
| curve-db20 | 0.000549465190776 | 71.966% | 4 | 59 | 1 |

Baseline fixed26 meanABS is 0.00195997413815. Both pass that target and the full/named guards on the two isolated coherent streams, then fail the complete224-case regression. Each arm processes all4259 named records as well.

All200 constant-curve streams, including all132 constant-control streams, q2 and the newAutoGain8, reproduce the baseline uint32exact. Each arm has1284 zero APIlatency readings. The DB arm preloads the original rawdB target and exact original amplitude lookup; no amplitude-log roundtrip is used.

Both worsen the known88.2kHz frequency/enable case: relativeRMS about1.984→3.364 and unexpected-ceiling count3492→11888. Existing near-unity strict passes are lost. Full failure lists and all nested193/192,195/194,199/198,224/223 mean flags remain in each RUN and the final JSON. These failures are decisive despite the isolated26 improvement.

All source, binary, baseline, input/reference and output pins verify. No post-result fallback, retuning, new capture, installation, merge or push occurred in this lane. Both prior curve hypotheses and these currentmain adaptations remain rejected.
