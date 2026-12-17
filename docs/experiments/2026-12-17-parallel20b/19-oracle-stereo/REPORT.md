# Fixed equal-power stereo-link discriminator

**The installed reference does not compress strong anti-phase SIDE like MID in this fixed panel.** All24 prospective streams completed:44.1/48/96kHz ×Hard/Soft ×MID/SIDE/left-only/right-only, identical fixed controls and original-frame scoring. SIDE steady gain is approximately−0.000028dB, while MID is−6.33..−6.35dB Hard and−9.70..−9.71dB Soft. Equal-power single-channel tones receive intermediate attenuation; left/right mirrored outputs are uint32exact. These observations support cancellation sensitivity compatible with b95's existing MID-derived detector, and provide no basis to replace it with an equal-energy stereo detector. They do not identify an entire vendor architecture.

## Protocol and prospective pins

The narrow root oracle authorization was frozen before this lane's captures; lane01 had completed. This lane reused its exact unchanged validated headless JUCE host, binarySHA`4efa53c93934…`, sourceSHA`b103f271ae92…`, component **IDX LIVE Intelligent Dynamics Stereo**, external version **15.5.79.262**, and ten pinned installed bundle metadata/executable files. Before any new stereo stream, one complete original cached48k Soft-burst stream reproduced **uint32exact including signedzero**, with identical public physical readbacks, original onsets and all before/after/final API latency0. `validation/RUN.json` preserves the result; any failure would have stopped new captures without an alternative host or recapture.

`GRID-FREEZE.json`, `GRID-EXECUTION-FREEZE.json` and `GRID-RUNNER-FREEZE.json` pin exact float32 source arrays, windows, controls, host/source/library/helper/data and runner before new outputs. Each stream has0.1s zero prefix,2s1000Hz tone,0.4s zero tail. MID=(s,s),SIDE=(s,−s) use peak.25; left/right-only use peak.3535533905932738 in their active channel. Total stereo input energies match to float32 source rounding; single-channel peak is√2 larger. Threshold−24dB,Speed10ms,Manual gain,Output0dB,Mix100%,PriorityOff,Tilt0. Every raw frame is retained.

One serialized host run created24 fresh actual instances plus24 separate no-audio public normalization preflights. Together with mandatory validation this is25 audio instances and25 no-audio preflights. The host uses public exact normalized setters checked by public numeric parser/inverse/readback,2in2out preparation,raw128-frame calls shortened only at genuine control/final bounds, no editor/audio device, no midstream resets, extra pre-roll,PDC,trim,resampling,delay/gain/phase fitting or sample shifts. All new reference and b95 API latency readbacks and defined direct input-relative L/R/MID/SIDE onsets are0. Callback-arrival/device latency is unmeasured in this synchronous headless host. Attack/filter timing remains separate.

## Fixed steady-state observations

Gain below is20log10(full-stereo outputRMS/inputRMS) over the predeclared final500ms of the tone, using known original samples without fitted gain. Single left/right values are identical, so the table lists one.

| kHz | Knee | Ref MID dB | Ref SIDE dB | Ref single dB | b95 MID dB | b95 SIDE dB | b95 single dB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 44.1 | Hard | -6.343765 | -0.00002810 | -3.347840 | -6.418838 | 0.00000000 | -3.419770 |
| 44.1 | Soft | -9.712740 | -0.00002810 | -7.795595 | -9.764876 | 0.00000000 | -7.841207 |
| 48 | Hard | -6.345577 | -0.00002814 | -3.349736 | -6.412970 | 0.00000000 | -3.413925 |
| 48 | Soft | -9.713894 | -0.00002814 | -7.796620 | -9.760912 | 0.00000000 | -7.837684 |
| 96 | Hard | -6.332045 | -0.00002812 | -3.336952 | -6.407088 | 0.00000000 | -3.408317 |
| 96 | Soft | -9.704682 | -0.00002812 | -7.788722 | -9.757166 | 0.00000000 | -7.834344 |

`RUN.json` retains all240 full/named window records:full,prefix,tone,first1/10/100ms,last500/20ms,fulltail,first10ms tail. `SUMMARY.json` retains every prescribed mode contrast, direct source symmetry and known-source normalized active-path comparison, plus complete steady scalar levels. All raw reference/core arrays remain private.

For both engines, MID outputs satisfyL=R numerically anduint32exact; SIDE satisfiesL=−R numerically, with signedzero-only bit differences retained rather than discarded. Both single-channel silent outputs are exactlyzero. Swapping the complete left-only output produces the complete right-only output **uint32exact at all three rates and both Knees**. Applying the prescribed Rsignflip to compressed MID output does not reproduce SIDE output: reference fullstream peak differences are.13208..16881. All source and output symmetry counts, signedzero differences and original-frame comparisons are explicit. Equal input total energy therefore does not yield equal attenuation in this tone test.

## Unchanged b95 comparison and limits

The immutable current-main`b95a63a145d0…` CAPI rendered all24 identical inputs with fresh instances, unchanged nominal physical controls and raw128 protocol. All6 SIDE fullstreams pass the descriptive RR+peak≤1e−4 waveform test; their RR is approximately3.24e−6 and peakerror8.35e−7. All18 MID/single fullstreams fail that same fixed test. Across240 records,24 reference-zero/undefinedRR records are retained;51 of216 nonzero-reference records pass. There are0 unexpected b95 clipped channel samples under both.989999 and legacy.99 definitions. b95 reproduces the broad cancellation/singlechannel pattern, while its steady MID/single attenuation is about.041..075dB deeper and its startup/transient waveform differences remain measured. This panel supplies mechanism evidence, not full sonic identity.

An independent savedarray scalar audit recomputes all240 original-window records using`math.fsum` sumofsquares: maximum ratio discrepancy2.23e−16,RR discrepancy5.56e−17,peakerror discrepancy0. All raw/npy reference pairs areuint32exact. `SCALAR-CROSSCHECK.json` preserves exact checks. No source change, candidate acceptance, fresh candidate holdout claim or perceptual/listening claim is made.

The observation is compatible with a detector sensitive toL+R cancellation, as b95 explicitly uses`mid=.5*(L+R)` before its analysis bank. It cannot distinguish all sum-derived, frequency-dependent, routing or correlated channel mechanisms, nor establish max/RMS/dualmono behavior on other signals. The fixed sine and known source scaling do not isolate every internal detector/filter/state contribution. No input/control/model changes, parameter sweeps, after-result reference queries or recaptures occurred. These24 new streams are now seen mechanism/development evidence.

`source.diff` is empty against private archived exact main`1d4bb919ea17…`;`SOURCE-MANIFEST.json` pins all source and library files. `harness.diff` and`HARNESS-DIFF.json` preserve the new scalar/payload harness versus lane01, with the capture host unchanged. `FINAL-PINS.json` is sealed only after capture/scoring/audit writers finished. Production source, wrapper387/state8944,UI,versions,device and installed plugins were untouched. Private captures,densearrays,binaries,sourcearchive and absolute-path metadata must remain local; only sanitized scalar reports should be published.
