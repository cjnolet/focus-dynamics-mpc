# W096: bounded Output-target identification

**The cached target-bin diagnostic supports W094's physical half-up law, conditional on the frozen arithmetic-error class.** All 46 prescribed settled windows contain its predicted target and exclude both adjacent 0.1 dB targets. This does not repair or waive waveform failures: W094 still misses 11 of the original 94 W062 records under peak ≤ 1e-6. No production correction or fresh acceptance is claimed.

The known dyadic pure-SIDE input makes `z[n] = 128 × alternatingSign[n] × leftOutput[n]` an observed gain. For a constant target over the original last 50 ms of each 250 ms segment, the telescoping 20 ms recurrence gives:

`T̂ = [α Σ z[s:e−1] + z[e−1] − (1−α) z[s−1]] / (αN)`.

This is a fixed difference-equation identity. There is no least-squares fit, adjusted waveform, optimized gain, alignment, sample masking or selected settling time. The interval accounts for each observed binary32 rounding cell and an a-priori local error class `|δ[n]| ≤ 8u32 (|h[n−1]| + |T|)`, plus a conditioning-aware binary64 reduction allowance. The class is an assumption tested for compatibility, not a claim about IDX's operation count or internal precision. The smaller `8u64` class is retained as a diagnostic.

| Cached rate | W094 targets compatible / windows | Both adjacent bins excluded | Old ties-away targets excluded | Continuous targets excluded | Smaller double class compatible |
| --- | ---: | ---: | ---: | ---: | ---: |
| 48 kHz | 23 / 23 | 23 / 23 | 1 / 23 | 14 / 23 | 15 / 23 |
| 96 kHz | 23 / 23 | 23 / 23 | 1 / 23 | 14 / 23 | 17 / 23 |

The widest primary interval is 0.0318277 dB. The old ties-away law is excluded at exactly −3.75 dB at both rates; W094 predicts −3.7 dB. Near-ties retain their exposed float bias: +0.249999046 maps to +0.2 dB, and −1.250000596 maps to −1.3 dB. Only 32/46 W094 targets satisfy the smaller double-arithmetic envelope, so exact target/recurrence precision remains unresolved. Compatible bins do not establish an exact waveform algorithm.

The plan and code were frozen before reference-array access. Six independently simulated double, binary32 delta-update and binary32 weighted-sum streams cover 864,000 frames; all prescribed target intervals contain the known targets and reject a 2% wrong-target control. The largest simulated local residual uses 20.0468% of its frozen bound. A separate same-worker audit verifies all 552 raw normalized readback rows, 46 events, component identity, zero reported API latency and saved-scalar classifications. It is not a second reviewer or a new waveform replay.

An initial pre-freeze metadata lookup expected nonexistent acquisition fields. SETUP-CORRECTION.json records the failure, original script hash and corrected sidecar resolution; equations and gates were unchanged. No reference driver or new capture was needed. No vendor loads, retained audio, source/Git/device changes, FIFO or modeled host delay occurred. This neutral Manual/Threshold-zero/pure-SIDE study cannot identify makeup ordering, active compression, Mix, limiting, audible equality or MPC CPU behavior. Full248/native/ARM integration remains outside this diagnostic.
