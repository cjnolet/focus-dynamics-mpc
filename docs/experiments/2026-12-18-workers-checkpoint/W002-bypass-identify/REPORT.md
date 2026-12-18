# W002 Bypass attribution

The existing Bypass-step fixture does **not** demonstrate a large failure of the later 10 ms enter / 20 ms leave transitions. Nearly all complete-program error occurs during initial active processing, before the first Bypass event. No DSP patch or timing change is justified from this fixture.

| Current E056 nominal CAPI | 48 kHz | 96 kHz |
| --- | ---: | ---: |
| Complete-program relative RMS error | .04111509 | .04110062 |
| Initial active segment relative RMS error | .12956966 | .12948263 |
| Fraction of squared error before first Bypass | 99.99999170% | 99.99996793% |
| Later Bypass-enter segment relative RMS | 1.643e-6 | 4.243e-6 |
| Later Bypass-leave segment relative RMS | 4.444e-5 | 8.686e-5 |
| Last Bypass-enter segment relative RMS | 1.723e-6 | 4.421e-6 |

All six later original stereo segments pass BOTH RR and peak <=1e-4. The final 100 ms of bypassed segments is exactly dry in reference and current output. The last 100 ms before the first Bypass event also passes strictly, indicating that the startup error has settled by then. These are selected cached programs, not a guarantee for arbitrary switching histories.

The source's own known blend algebra reproduces its cached output within4.54e-9 peak after accounting for float output rounding. An always-active current-core counterfactual and unfitted stereo determinant do not reject a common scalar explanation, but the input has constant MID .08 and SIDE .01, so collinearity is a weak discriminator. Passing this necessary condition does not prove a sole Bypass cause. In CACHED-RESULT.json, `hypothesis_supported` means only not rejected by that specific necessary-condition test; the interpretation in RESULT.json governs the scope.

A separately frozen sparse transfer diagnostic recovers behavior consistent with the existing 10/20 ms laws. For example, at48k enter the measured-reference-plateau-normalized transfer is .367117 at10ms, while current's control transfer is .367114; at96k it is .367490 versus .367497. No gain, time or phase was fitted, and those inverse ratios were never used to rescale acceptance arrays.

The remaining initial error is not uniquely assigned to the compressor. Initial Bypass/blend state and Threshold/Knee/wet startup are confounded. In particular, current non-Bypass reset starts blend at1 even for requested partial Mix. The new proposed first-frame-nonzero SIDE programs can distinguish requested-Mix initialization from the current neutral initialization without involving the detector or limiter.

## Root-only frozen discriminator

ORACLE-PROPOSAL-FREEZE.json registers exactly10 new4.1s programs:48/96k × constantMix17/63/100, Mix changes while bypassed, and Output changes while bypassed. Every input sample is L=1/64,R=-1/64; Threshold0/Hard/Manual makes dynamic attenuation neutral, and the signal begins at frame0 with no extra preroll. Repeated non128-aligned switching includes rapid reversals. The Output/Mix cases distinguish continuing, frozen or reset gain/Mix state from a Bypass time-constant error.

`prepare_payload.py --destination NONEXISTENT_ABSOLUTE_ROOT_CAPTURE_FOLDER` materializes the exact root-only acquisition payload and validates it against the known capture schema. It never loads a plugin. The generator shares only two identical per-rate inputs across the ten programs. Casewise worker schema validation has already removed every temporary audio file. Root alone may authorize and execute a reference capture after its exact cached validation replay. The proposal is not a source candidate and grants this worker no Waves permission.

Coverage:2 cached complete programs and their8 original segment windows;4 current-core counterfactual streams across the attribution and transfer diagnostics. No new reference calls, no production/source/Git/device changes, no stored audio arrays. Candidate all224/fresh/native/CPU acceptance is inapplicable because no model change is selected. This narrows the next target; it does not fix or certify all Bypass histories or audible identity.
