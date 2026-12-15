# FOCUS Dynamics — user guide

FOCUS Dynamics is an experimental stereo adaptive spectral dynamics processor intended for MPC standalone. The current release is a desktop-testable DSP prototype, not an installable MPC effect.

## What it does and why it is useful

Ordinary broadband compression changes the gain of the entire signal. FOCUS divides audio into 24 overlapping, complementary frequency bands, estimates their energy relative to neighboring bands, and applies smoothed attenuation where energy is excessive. This can help control dominant resonances, reduce masking and improve perceived separation without turning down the entire signal. It is not a static EQ, limiter, mastering loudness target or guaranteed replacement for Waves IDX. Results depend on the source.

## Controls

| Control | Range | Behavior |
|---|---|---|
| Amount (Focus) | 0–100% | Scales adaptive attenuation; zero disables attenuation |
| Tilt | -1 to +1 | Negative favors low-frequency attenuation; positive favors high-frequency attenuation |
| Hard / Soft | toggle | Hard uses faster attack/release (3/60 ms); Soft uses 15/180 ms |
| Input | -24 to +24 dB | Gain before analysis and processing |
| Output | -24 to +24 dB | Gain after mixing |
| Mix | 0–100% | Blend processed and input-gain-adjusted dry audio |
| Delta | toggle | Monitor the difference between dry and processed audio, scaled by Mix |
 
Stereo linking is always enabled in the current core. Gain reduction is limited to 12 dB per band. There is no explicit lookahead delay, but filters alter phase. Auto gain, HQ mode, touchscreen controls, Q-Link mapping and factory presets are planned, not available.

## Suggested starting points

These are manual starting settings, not validated presets. Keep input/output at 0 dB initially and level-match by ear.

| Source | Focus | Mode | Tilt | Mix |
|---|---:|---|---:|---:|
| Kick | 25% | Hard | -0.2 | 70% |
| Bass | 30% | Soft | -0.3 | 80% |
| Vocal | 25% | Soft | +0.2 | 80% |
| Synth chords | 35% | Soft | 0 | 80% |
| Drum bus | 20% | Hard | 0 | 60% |
| Mix bus | 10% | Soft | 0 | 50% |

Start with low Focus, increase until the problem is controlled, then reduce if transients or tone suffer. Use Delta to hear what is being removed once a host exposes it. Match loudness before judging improvement. Avoid clipping downstream: this is not a limiter. On dense house drops, try subtle processing on the synth or drum bus before applying it to the master.

## Current usage

The command-line renderer processes raw interleaved stereo float32 samples; it is not a DAW plugin. See [build instructions](BUILD.md) and [comparison instructions](COMPARISON.md) for WAV-based use. No native MPC UI or installable package exists yet.
