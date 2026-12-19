# Music excerpt comparisons

The actual built VST3 is sample-exact to the reference in **one of six** complete music profiles. **Five of six meet the original strict waveform gates**, including that exact profile; the other four passing profiles have small nonzero residuals. The known-risk Bell profile remains a large failure. The native 387-parameter candidate is sample-exact in five of six profiles, so native and built-plugin results must remain separate. No human listening or ABX test was conducted. Full sonic and audible identity remain unverified.

![Native and built-VST3 waveform residuals, with a bound for the failed Bell profile](images/h100-real-music-residual.svg)

## Complete-profile results

| Anonymized profile | Native/reference relative RMS | Built VST3/reference relative RMS | Built VST3 status |
| --- | ---: | ---: | --- |
| Mix 1 — Bell | 0.4571542625 | **[0.4571534684, 0.4571550567]**, bounded | **Failed: 24 definitely failed records** |
| Mix 1 — Shelves | 0, sample-exact | 1.6510548776e-7 | Strict pass, not sample-exact |
| Mix 2 — Bell | 0, sample-exact | 6.3580103036e-7 | Strict pass, not sample-exact |
| Mix 2 — Shelves | 0, sample-exact | 8.5689192056e-7 | Strict pass, not sample-exact |
| Mix 3 — Bell | 0, sample-exact | 0, sample-exact | Strict pass and sample-exact |
| Mix 3 — Shelves | 0, sample-exact | 3.9682869213e-8 | Strict pass, not sample-exact |

The five passing built-plugin profiles retain all 195 original full/named strict records. Their maximum peak error is `2.759695053100586e-5`. These are waveform metrics, not a perceptual similarity percentage or listening result.

For those five profiles, complete native output equals the saved reference output. The measured actual-plugin/native metrics therefore also measure actual-plugin/reference error. The Bell risk profile lacks that identity. Its actual-plugin/reference relative RMS interval is rigorously bounded at `[0.4571534684119264, 0.4571550566838738]` and its peak-error interval at `[1.5096605402372578, 1.5096943992234966]`, using triangle/reverse-triangle norm bounds with outward numerical padding. These intervals are **not invented direct measurements**. Its small plugin/native residual, `9.544179427595554e-7`, must not be presented as plugin/reference error.

All 234 native/plugin format records meet their strict gates, but the original all-six-format-streams-bit-exact gate remains **false**. Passing that format comparison does not pass the Bell reference failure. Actual VST3 clipping counts for the risk profile are unmeasured and must not inherit the native result. The native Bell full STEREO record has two unexpected-clipping records and 2,400 unexpectedly clipped samples at each tested clipping threshold; these remain **native-only** results. The other five actual-plugin profiles have no unexpected clipping in their measured records.

All six native candidate outputs equal the previous baseline outputs. This batch adds real-music coverage and identifies a small format gap; it does not demonstrate a native candidate improvement over that baseline.

## Inputs and parameter events

Three private 30-second full-mix excerpts were each tested with a Bell and a Shelves profile: **90 seconds of unique input, 180 seconds processed, 7,938,000 processed stereo frames**. These inputs are 44.1-kHz, 24-bit stereo. The comparisons keep their original event positions and callback schedules. No sample alignment, gain/phase fit, delay compensation or extra preroll was applied. This music batch establishes no other sample rate or MPC hardware behavior.

All six profiles request Priority gain before Frequency in each event. Their requested physical values are:

| Event time | Priority gain, all profiles | Known-risk Mix 1 Bell frequency | Other five profile frequencies |
| --- | ---: | ---: | ---: |
| 0 seconds | +6.3 dB | 1,000 Hz | 1,000 Hz |
| 5 seconds | −18 dB | 20 Hz | 120 Hz |
| 10 seconds | +18 dB | 20,000 Hz | 20,000 Hz |
| 15 seconds | 0 dB | 1,000 Hz | 1,000 Hz |
| 20 seconds | −9.3 dB | 120 Hz | 120 Hz |
| 25 seconds | +12.7 dB | 5,317 Hz | 20 Hz |

All profiles use Tilt −2.7 dB, Threshold −24 dB, Mix 100%, Output +6 dB, Speed 44 ms, manual Auto Gain and Priority On. Bell profiles use Hard Knee and Bell throughout. Shelves profiles use Soft Knee and Low Shelf through the 15-second event, then High Shelf at 20 and 25 seconds. These are requested values, not a guarantee of the reference's later held frequency. The [sanitized control schedule](measurements/2026-12-19-idx-live-h100-real-music-controls.json) records all six profiles.

The risk profile's 20-kHz public readback after its 10-second setter becomes normalized zero (20 Hz) by the frequency preread at 15 seconds. That preread follows the Priority setter in the same 15-second event. The evidence bounds the transition between these reads; it does not locate it to an exact callback or prove it happened before the entire 15-second event. No hardcoded feedback or audio correction was applied.

## Evidence and limits

Sequential local-first copies of the source files made these comparisons possible after the earlier incomplete excerpt-transfer attempts. The [earlier completion/status document](H100-COMPLETION-UPDATE.md) remains an accurate historical snapshot of those attempts. No private paths, track names, source media, reference output or dense sample arrays are included here.

The independent [native music review](measurements/2026-12-19-idx-live-h100-real-music.json) checks all six schedules, complete delivered-input/callback hashes and original scalar gates. The [actual built-plugin music review](measurements/2026-12-19-idx-live-h100-real-music-vst3.json) retains the measured identity-chain metrics, rigorous risk bounds and false original format-bit-equality gate. The [original plotting script](plots/plot_music_residual.py) reads only these sanitized scalar files.

The [experimental checkpoint](EXPERIMENTAL-IDX-LIVE-H100.md), including state compatibility, untested concurrency and MPC runtime/saved-project/CPU gaps, remains applicable. Reported callback latency was zero, measured separately from filter peak timing. Exact sample equality in selected profiles does not establish universal audible identity.
