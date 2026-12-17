# Transient control timing research

Defer the proposed gain averaging change and retain the 0.2.3 DSP. Its average waveform error improves, but every parallel Auto Gain validation clip worsens, and slow Speed averages worsen in both instrument sets.

The frozen experiment averages each Soft band gain with its previous frame gain. Hard processing, public controls and declared audio latency stay unchanged. This adds roughly half a frame of control delay.

| Dataset | Clips | 0.2.3 mean error | Candidate mean error | Improved / regressed / unchanged |
|---|---:|---:|---:|---:|
| original248 | 248 | 0.042837 | 0.039989 | 135 / 40 / 73 |
| independent_bursts | 9 | 0.125755 | 0.108785 | 6 / 0 / 3 |
| musiclike-holdout | 32 | 0.069798 | 0.064182 | 20 / 8 / 4 |
| musiclike-holdout-v2 | 32 | 0.081345 | 0.076995 | 15 / 13 / 4 |

Both procedural instrument sets were used only for validation after the candidate was frozen. At 48 kHz the parallel Auto Gain group worsens from 0.082808 to 0.092468; at 44.1 kHz it worsens from 0.100212 to 0.109150. All four clips regress in each set. The slow400 group also worsens in both sets. These tradeoffs are not resolved by the average improvement.

The onset diagnosis remains useful: with matched silent pre-roll, the first 5 ms accounts for 96.69% of the Soft −36 dB, 10 kHz tone’s squared residual. Matching the reference’s half-second pre-roll changes the original neutral comparison average only slightly, so it is a necessary verification correction but does not explain the onset mismatch.

Long steady tones also retain a separate phase and harmonic distortion gap. For 1 kHz Soft Speed 10, IDX measures +0.05765° phase and −59.39 dB THD; 0.2.3 measures −0.00565° and −75.22 dB, and the proposed averaging measures −0.00553° and −75.19 dB. Control lag does not resolve that behavior.

Core allocation, variable-block, stereo and anti-phase tests pass. Strict sample identity still fails on 206 of the 248 original comparisons and all 73 new burst/instrument comparisons. The instrument mixtures are synthetic validation signals; no recorded-music listening validation was performed.

The ignored raw archive is `/Users/cnolet/Documents/New project 2/focus-dynamics-mpc/measurements/transient-research-20261215`. It contains the independent burst captures, source variants, binaries, scripts, manifests and full grid evidence. Keep audio and executables out of Git. The accompanying JSON records every comparison and the explicit source/renderer hashes.

Baseline renderer SHA256: `305d6ee80d9dc8cbd5a55f1dc7281fffa7b6f47114fcd9dd65f38349cd689f71`

Candidate header SHA256: `d32373dfa8b6d7d9ac34ba1efa3a89ca167fcef792d57728305ed58fbc8d5005`

Candidate renderer SHA256: `ea06a3bc9669f765a2b5df15ec4494f6a7c94fc4543002fcb5432ef749cb2773`
