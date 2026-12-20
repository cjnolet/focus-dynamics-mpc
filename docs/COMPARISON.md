# Current comparison target

Version 0.5.0 targets **IDX LIVE Intelligent Dynamics Stereo** to satisfy the user's lower-latency priority. It does not reproduce standard IDX's fixed delay. See [the current report](LOW-LATENCY-0.5.0.md) and [independent fresh cases](LIVE-INDEPENDENT-VALIDATION-0.5.0.md). The old comparator removes only its declared latency for analysis; none is inserted into the new engine.

The material below is the historical Standard-IDX research record. Its captures, delay constants and pass counts must not be presented as current Live validation.

# Waves IDX comparison and tuning

Use a licensed Waves IDX installation. Waves binaries, source and reference audio are not distributed. The comparison renders the compiled C++ core using the same audio settings as IDX. Internal detector coefficients may be fitted; user controls are never remapped.

## Setup
```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r scripts/requirements.txt
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
python scripts/compare.py generate
```

The tested reference on this Mac is:
- Shell: `/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3`
- Component: `IDX Intelligent Dynamics Stereo`
- Reported latency: 1343 samples at 48 kHz
- Pedalboard compensates the plugin latency in returned audio. Noise cross-correlation measured zero residual delay; do not pass 1343 to `--latency` for these captures.

The Waves support and licensing services required running the reference host outside the development sandbox. No Waves files were changed.

## Identical settings
```sh
python scripts/compare.py list --reference '/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3' --plugin-name 'IDX Intelligent Dynamics Stereo'
python scripts/compare.py render --reference '/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 15.5.vst3' --plugin-name 'IDX Intelligent Dynamics Stereo' --settings scripts/settings/idx-soft-threshold24.json --out measurements/soft24
python scripts/compare.py compare --out measurements/soft24
python scripts/compare.py tune --out measurements/soft24
```

Comparison reads the controls from the capture manifest. If `--settings` is provided, it must resolve to those same settings. Render manifests include the exact component name, host latency behavior, settings and SHA-256 hashes of input WAVs. Earlier development captures may lack hashes. Each reference file is rendered with a fresh plugin instance and reset state. Output directories must be new to avoid mixing captures. Enum strings retain IDX's trailing spaces.

`list` prints the audio controls and host Bank selector, omitting generic MIDI parameters. Bank preset browsing is not implemented in Focus. Expand any preset into its audio controls before passing settings to the renderer; unsupported keys fail explicitly.

If Waves hosting is unavailable, use a licensed DAW to render stereo float32 WAVs at 48 kHz with no normalization and fresh state for each file. Supply the same settings and a manifest. Measure any residual delay separately and use `--latency` only for that uncompensated delay.

## Objective and limits

The 22 deterministic probes cover frequencies, levels, stepped tones, multitone, noise, bursts and asymmetric stereo. The objective measures time-resolved log spectral energy in nine bands across both channels, keeping target bins above -85 dB. Every fifth alphabetically sorted probe is held out. The optimizer fits only internal compression strength, detector threshold offset, release multiplier and soft-knee width.

The `tune`/`--calibration` workflow is historical and requires `--exe` pointing to a pre-0.4 renderer. The current structural engine has no scalar calibration hooks. For archived renderers, `fit.json` contains a provisional internal calibration, held-out error and optimizer status. Inspect the status and validate additional settings before applying constants. Use `--calibration fit.json` with `compare` to evaluate a fit. The spectral objective includes low-energy harmonics and transients, so it does not directly measure perceptual similarity. It is not a null test or evidence of sonic identity.

## Initial session, 2026-12-15

The original Amount-based prototype was replaced with threshold-dependent dynamics and the direct IDX audio controls. At threshold -24 dB, speed 10 ms, Soft knee, Manual gain, full Mix and priority disabled, the initial revised detector had 3.86 dB held-out spectral RMSE. A provisional three-coefficient fit reduced this to 2.56 dB; it reached its 20-evaluation limit and its release parameter reached the lower bound. Those constants improved training errors at additional thresholds and Hard knee and became the current starting defaults. Soft-knee width was subsequently exposed for future offline fitting; the initial fit kept it at 6 dB.

Soft-knee Auto Gain was measured independently at thresholds 0, -1, -2, -3, -6, -12, -24, -36 and -48 dB and follows `max(0, (-threshold - 2.4) / 4.14)` dB on the tested noise probe. See [the committed measurement summary](measurements/2026-12-15.json) for current results and capture details. WAV captures remain local under ignored `measurements/`.

Next work includes broader speed/priority/tilt sweeps, reference limiter characterization, sample rates, explicit transient and harmonic measurements, level-matched music listening, MPC CPU/hardware validation and interactive desktop UI review. That initial causal 24-band model differed measurably from IDX, especially in knee, frequency response and transients; it was replaced in 0.2.2. Live IDX is a separate component and has not been tuned.

## Expanded waveform verification

The [expanded waveform suite](WAVEFORM-VERIFICATION.md) finds 208 differences in 248 comparisons. It includes phase, gain, harmonics, envelopes, reference repeatability and additional sample rates. The 0.2.1 corrections keep Tilt active independently of Priority and normalize priority-shape energy. The core is still not equivalent to IDX. Use the waveform verification CLI alongside the spectral fitter; a lower spectral score alone does not establish identity.

## Streaming engine 0.2.2

The [0.2.2 spectral engine report](SPECTRAL-ENGINE-0.2.2.md) documents the new phase-preserving bank, lookahead limiter, 68.3% reduction in mean relative waveform error, and five individual regressions. Strict equivalence remains unachieved. Historical 0.2.0/0.2.1 reports above retain their original source hashes and metrics.

## Detector and control refinement 0.2.3

The [0.2.3 engine report](SPECTRAL-ENGINE-0.2.3.md) covers coherent-mid detection, asymmetric spectral windows, frequency-dependent Soft timing, Fast compensation, fixed Tilt pivot and refitted Priority curves. Mean relative waveform error falls a further 61.5% versus 0.2.2; 206/248 strict comparisons still fail. Both procedural-music sets improve in every setting average, with individual transient regressions retained. The limiter experiment remains deferred.

## Resonant Priority shelves 0.2.4

The [current engine report](SPECTRAL-ENGINE.md) documents resonant shelf magnitudes and sixteen-band amplitude normalization, retaining every Bell output. With matched initialization, active mean relative error is 0.0477628 versus 0.0510755 in 0.2.3 and 0.131764 in 0.2.2. Original strict checks still fail 206/248. New unfitted shelf-setting comparisons improve 22.4% on average with six individual regressions. The grids can be recaptured with scripts/capture_priority_grid.py and checked against the compiled renderer with scripts/analyze_priority_grid.py; reference WAVs stay local.

## Gain controls 0.3.0

[The gain-control report](GAIN-CONTROLS-0.3.0.md) records wet-only routing, 20 ms gain/Mix smoothing, native target timing and the separate Hard-knee makeup curve. Dynamic captures use fresh `reset=False` streaming from the first call and a stable initial buffer; initial `reset=True` streaming can advance the target clock during latency flushing. Nine fresh low-level off-grid Hard gain-stage automation cases pass both strict gates. Procedural mixtures improve without individual regressions; the original static gate still rejects 206/248.

## Structural engine 0.4.0

[The structural report](STRUCTURAL-ENGINE-0.4.0.md) covers analytic FIR synthesis, continuous rectification, measured gain laws, native control staging and the zero-Threshold range limit. Mean active error is 68.1% below 0.3;205/248 strict original checks still fail. Actual wrappers agree with the core. Full sonic identity remains unestablished.
