# W051: reciprocal Threshold drive as the minimum-gain authority

**The fixed candidate is rejected for lack of the declared improvement. All 23 measured output streams are bit-exact to current E056.** It therefore makes no measured sonic correction on this panel, despite changing the internal floor state substantially. There is no development qualification, source promotion or identity claim.

The experiment replaces exactly one assignment: after the unchanged positive Threshold-drive update, `thresholdAmplitude=1./thresholdDrive` replaces the separate negative-amplitude smoother. The existing minimum gain remains the eighth power of that amplitude through the original three squarings. Reset remains unity. Drive targets and smoothing, analysis/envelopes, curve/Knee laws, shelves, output gain, Mix, bypass and all seven other headers are unchanged. The now-unused target expression remains, keeping the patch to one line. No additional state, parameter, fitted coefficient, queue or audio FIFO is introduced.

This tests a different question from the prior attack/release time-scale, reciprocal Knee and curve-domain experiments: whether the independent positive/negative Threshold trajectories give the wrong floor during control changes. The preparation inventory checks 650 prior `dynamics.hpp` files and finds neither an identical header nor this reciprocal floor assignment. Relevant prior source/reports are pinned. This is a documented scope/identity search, not proof that every semantically equivalent historical source was absent.

PLAN-FREEZE.json SHA256 `ad9992fa50bebd1c790eb4a8b5169ccb4a2ba7599e1747f9b5fb6068de85ea2b` precedes every engineering and candidate waveform output. One candidate was tested; there was no sweep or post-output alternative.

The fixed panel is the current default19 plus four Threshold-automation targets: `adjust-threshold-r48000`, `adjust-threshold-r96000`, `warm-threshold-speed10-r48000`, and `warm-threshold-speed40-r48000`. These are two adjustment programs/rate or Speed analogues, not four independent music sources. All 23 full, 927 original named and two supplemental prefix-alias records complete: 952 total. Original windows, projections, reference-zero flags, undefined/floored-RR flags, full samples and both clipping conventions are retained.

| Four-target full-record mean | E056 | Reciprocal floor |
| --- | ---: | ---: |
| Absolute RMS error | 0.00136884320417 | 0.00136884320417 |
| Relative RMS error | 0.0141597027063 | 0.0141597027063 |
| Peak error | 0.0328563465737 | 0.0328563465737 |

The prospective target required at least 1% lower target ABS and RR with nonincreasing peak. It fails because there is no change. All panel means are likewise identical. There are zero strict losses, zero material regressions, zero clipping-count increases and zero positive-delta scalar records. Root conditional full248 and advanced engineering work are not justified by this result and were not run.

Actual waveform equality is stronger than equal rounded summary metrics: all 23 candidate raw float32 byte hashes equal the existing accepted baseline arrays. Before candidate output, all 23 streams were also freshly rendered with the baseline library and checked uint32-exact to those arrays, with exact original scalar metadata. Hash verification reads existing arrays only; no candidate arrays or duplicate corpus were saved.

Minimal C++ engineering passes at 8/44.1/48/88.2/96/192 kHz: 24,576 reciprocal/domain sample checks, 393,216 band-floor checks, 12 reset checks, six neutral and six active input-relative impulse-onset/API-zero cases. Maximum `D*A-1` absolute error is 1.10384117e-16, below the frozen 2^-52 bound. The candidate amplitude differs from the original independent smoother by as much as 0.819718822 in these procedural controls. That state change has no observable output effect on the measured reference panel; the test does not prove the floor is inactive for every possible signal.

Mathematical reciprocal equality at a steady Threshold does not imply bit-exact equality between the old float lookup and `1/amp(-T)`. A 481-point legal Threshold grid finds maximum absolute static amplitude difference 7.00681815e-8. This difference is retained rather than claiming exact static-law preservation.

The independent saved-scalar/source audit imports neither the frozen scorer nor DSP helpers and runs no audio. It passes 2,168 checks, independently verifies all 952 scalar records and gate conjunctions, uses `math.fsum` for panel/target means, checks original flags/source/patch identities and confirms zero saved audio arrays. It is a same-worker audit, not an independent-person or second-capture acceptance claim.

Two setup observations are retained separately. An exploratory metadata print indexed a control dictionary as a sequence and failed before lane/model creation. The first execution used system Python without NumPy and failed during imports before engineering or waveform output; execution then used the existing repository virtual environment. Neither correction changed the frozen source, plan, data or gates.

All processing uses fresh current-main cores, original 128-frame calls shortened only at original event boundaries, and original fixed alignment. No per-case gain/time/phase fit, resampling, extra priming, clipped-sample omission, Waves/reference load, Git/index action, production or native-wrapper edit, device install or restart occurred. Every API latency readback is zero, and causal floor/control smoothing is kept separate from added signal latency. Fresh references, actual387 native/ARM/state/UI, ASan/UBSan, hardware CPU, listening and audible identity were not tested. FINAL-PINS.json seals the completed lane after all execution writers close.
