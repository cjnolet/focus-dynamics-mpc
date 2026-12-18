# Quick Match recent-level matching

Quick Match now estimates Output from recent stereo input and processed levels, including partial Mix, limiting, and the preceding control history. It changes only Output, within −30 to +24 dB. Its fixed-size meters retain powers and gain states for 65 Output settings; they retain no audio samples. Meter history is 300 ms. Audio API latency and measured signal onset remain zero samples.

Mix 0, requested Bypass, silence and reset have no matching authority. An already matched, settled Output stays unchanged within the derived binary32 power-roundoff bound. The guard also verifies that the requested Output has actually been processed, so a new host knob request cannot inherit an old neutral state.

The public procedural regression covers partial Mix, clipping boundaries, stereo bursts, and Threshold, Auto Gain, Knee, Priority, Tilt and Mix changes 50 or 600 ms before a click, at 48/96 kHz. Each selected Output is independently replayed with the original non-Output history and an external raw-sample meter.

| Recent-level checks | Previous E056 core | Corrected core |
| --- | ---: | ---: |
| Within ±0.1 dB | 38/72 | 72/72 |
| Largest absolute error | 5.12428 dB | 0.0100815 dB |
| Reset and variable-block comparisons | Recorded | 24 + 24 exact pairs |

An additional 32-program native panel passes all 96 recent-level checks, maximum error 0.00676 dB. Native/core parity, Output-only changes, state/reset and parameter contracts also pass on the broader 75-program/225-click panel. The neutral regression checks direct and SDK-normalized unity, new and unsettled knob requests, meaningful level errors, history and reset. The existing SDK host-ownership test passes unchanged.

The exact integrated source passes all 11 repository CTest targets with the MPC SDK. All 248 button-unused complete waveforms remain bit-identical to accepted E056. Normal and ASan/UBSan research suites pass for the selected guard and tests. Native, ARM32 and ARM64 builds complete with zero SDK validation errors or warnings. FreqHeads, UID FQsg, all 387 ordered parameters, four programs and the 8,944-byte version-2 state contract are preserved. No hardware installation was performed.

Important scope: this matches recent levels, rather than predicting later content. The public panel retains 22 future-window misses, and other changing-control examples differ by several dB after the first click. The exact IDX Live button algorithm and overall audible equivalence remain unverified. Let major control changes settle before comparing later audio.

Historical failed results remain recorded. W046's fixed 1e−12 numerical reducer check failed; W049 and independent W052 established a rate/power-dependent roundoff bound in a new qualification epoch. The original W052 notification probe included an old DSP header through a quoted relative include; the real integration test caught the neutral Output nudge, and W063 corrects it. W063's unconditional equality-to-the-old-prototype aggregate remains false because twelve neutral cases now preserve the correct knob value and a live display counter varies with scheduling. Their own native/core, controls, state, reset and latency contracts pass. Root acceptance is scoped to this intended behavior change and the final integration checks; it does not relabel those historical aggregates as passing.

The unused clip-loss telemetry removal saves 520 bytes and reduced local desktop process time by about 7% versus the earlier counterfactual-meter prototype. That precursor benchmark remains about 31–32% above E056; no MPC CPU or audio-interface roundtrip measurement is claimed.

See [the sanitized validation summary](measurements/2026-12-18-quick-match-recent.json). Reference media and generated audio are excluded; the public tests generate samples in memory and discard them casewise.
