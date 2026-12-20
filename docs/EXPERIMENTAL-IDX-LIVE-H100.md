# IDX Live matching integration checkpoint

This is an experimental source checkpoint, not a release or a claim of audible or universal identity with IDX Live. The package version remains 0.5.5. It combines the reviewed causal DSP candidate, control-history persistence, Quick Match authority and observer work, recognized-unit text parsing, and the macOS VST3 build finalizer.

## What changed

- Priority, Tilt and Mix retain their measured control history across supported state save/restore paths. Physical text, normalized automation and host display values are distinguished.
- Quick Match observes rectified input/output taps through the measured filter and ratio recurrence. Applying a match adjusts Output through the reviewed authority path; cached display and application timing remain distinct.
- Recognized physical unit suffixes use the same numeric parsing path as clean values.
- Desktop VST3 preserves exact binary32 normalized updates for the three history-aware Priority/Tilt/Mix parameters through a narrowly scoped, build-local JUCE wrapper. Ordinary JUCE parameters keep their original approximate-equality gate.
- C++ consumers disable floating-point contraction. The macOS build validates the final VST3 manifest and identity, then applies an ad-hoc signature after JUCE generates the manifest.

## Validation and its limits

| Evidence | Result | Limit |
| --- | --- | --- |
| Actual macOS arm64 Release project | Builds successfully; all 12 configured CTests pass | Optional archived Standard tests are not enabled |
| Final VST3 package and actual host | Strict JSON, IDs, exports and signature pass; 44/44 public-host comparisons and all 28 saved-reference hash targets remain unchanged with the delivery repair | The other 16 are owned-format-only comparisons; no real-editor or universal automation claim |
| Exact VST3 requested-state delivery | All 24 state arms pass, versus 12/24 previously; all 12 repaired collision payloads match the direct Processor oracle | Across all 24 arms, 22 payloads are byte-identical; two legacy ordinary forms retain parameters/audio while re-emitting added manual Output authority |
| Native/ARM32/ARM64 MPC source | Builds and bounded native engineering checks pass | ARM modules have not been executed on MPC hardware |
| Frozen 199-case replay | All complete candidate streams preserved relative to the frozen predecessor; no strict, material or clipping regression | This is inherited cached evidence, not 199 new independent reference captures |
| Corrected direct-text reference epoch | Six of six complete streams are sample-exact; 456 waveform records pass at 48/96 kHz | Separate control-ingress epoch; original two Priority failures and their 64 records remain historical failures |
| Concurrent pre-unit-parser baseline | Six of six streams differ; 264 strict failed records become zero in the candidate | Specific recognized-unit and automation tests, not a universal similarity score |
| Twelve prespecified combined-control holdouts | 11/12 complete streams sample-exact versus baseline 4/12; strict failed records fall from 84 to 27, with 57 improvements and no regressions | The predeclared Bell order-risk case retains 27 strict failures and seven unexpected-clipping records; full parity remains failed |

The six updated contract tests retain cold Bypass, callback-partition, onset-threshold and old Quick Match loudness-objective differences as printed diagnostics. Passing the revised tests establishes their stated contracts; it does not turn those historical discrepancies into passing reference comparisons. Neutral causal onset and callback latency metadata are measured separately from filter peak timing. Hardware/interface latency and MPC CPU cost are unmeasured.

## Compatibility

FreqHeads branding, the native `FQsg` UID, all 387 ordered parameter IDs, 15 persistent controls, four programs, existing UI assets and the base state version are preserved. Ordinary native state remains 8,944 bytes when no additional history is needed. Optional history and Output authority extensions may produce 8,976, 9,040, 9,072, 9,080 or 9,112-byte chunks. The new reader supports the tested legacy forms; older readers reject unsupported extension lengths. Extended desktop history uses its distinct XML root. This checkpoint has not been installed on MPC hardware and saved-project behavior on hardware is unqualified.

## Remaining discrepancies

- The original Bell frequency/Priority feedback path remains failed. The newest predeclared 44.1-kHz Bell order-risk holdout has relative RMS error 0.0785886787, peak error 0.638784558, 27 strict failed records and seven unexpected-clipping records. Its full STEREO record counts 104 unexpectedly clipped samples at each tested clipping threshold; seven is the count of records, not samples. A diagnostic following observed frequency feedback does not repair the original requested-control path.
- The original VST3 epoch retains its twelve adjacent-float requested-state persistence failures. The new exact-delivery epoch repairs those twelve specified arms before saving, rather than changing component restore. Arbitrary fine-update histories, Quick Match origin and concurrent state/control behavior remain unqualified.
- The corrected all-numeric physical-text host independently reproduces all 208,013 cached reference frames before its six fresh comparisons. That new epoch does not relabel older bad-helper captures as passes. A separate 96-kHz impulse begins at frame zero and peaks at frame 257 in reference and candidate: the filtered peak is reported separately from first-output timing and zero API latency; no waveform is shifted.
- Real editor/button behavior, broad concurrent control/state use, untested parameter combinations, audible identity, and MPC runtime/CPU validation remain open.

The [exact-delivery review](measurements/2026-12-19-idx-live-h100-exact-delivery.json) records the actual new binary/state/audio checks and legacy representation caveat. The [held-out review](measurements/2026-12-19-idx-live-h100-heldout.json) retains every case, including the Bell and clipping failures. Prior reports describe their original source/binary epochs; these follow-ups do not rewrite them. The hardened generator produces exactly the reviewed compiled wrapper bytes while rejecting destinations throughout the JUCE checkout. It does not publish or modify that upstream checkout.

Real-music excerpt measurements and listening are not yet qualified by this checkpoint.

No reference audio, dense sample arrays, vendor code/extracts, SDK implementation or generated binaries belong in this source checkpoint. Reference and test audio are procedural or transient and cleaned case by case.
