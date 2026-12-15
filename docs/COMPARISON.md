# Waves IDX comparison

Use a licensed Waves IDX installation. No Waves binaries or source are distributed. This harness compares the actual compiled C++ core (not a Python approximation) with reference renders. It is not yet runtime-validated.

## Setup
From the repository root:
```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r tools/requirements.txt
c++ -O3 -std=c++17 -Iinclude tools/render.cpp -o focus_render
python tools/compare.py generate
```
Locate your installed Waves VST3 or AU shell and identify the IDX plugin name using your host. For example:
```sh
python tools/compare.py list --reference "$WAVES_SHELL" --plugin-name "$IDX_NAME"
```
Create settings.json using the exact discovered parameter names and values (including mode, amount, tilt and gain as available). Do not assume units or names. Disable automatic gain where possible and document all settings. Then:
```sh
python tools/compare.py render --reference "$WAVES_SHELL" --plugin-name "$IDX_NAME" --settings settings.json --out measurements/soft50
python tools/compare.py compare --exe ./focus_render --out measurements/soft50 --amount .5
python tools/compare.py tune --exe ./focus_render --out measurements/soft50 --amount .5
```
Repeat for each amount, tilt, input level and mode using a new output directory and settings JSON. Use --hard for the candidate hard mode. Measure reference latency separately and pass --latency SAMPLES if needed. Do not assume zero latency. If Waves shell hosting fails, render the generated probes in a licensed DAW at 48 kHz stereo float32, with identical lengths, no normalization and fresh plugin state per file, and place them in the same output directory with original filenames.

The probes include level sweeps across frequencies, stepped tones, multitone, noise, bursts and asymmetric stereo. The objective is time-resolved log spectral energy error across nine frequency bands and both channels. Every fifth probe is held out. The initial optimizer fits amount, tilt and output gain only, not internal attack/release or filter coefficients; fit.json is a candidate control mapping, not an automatic DSP rewrite. Review held-out error and listen to level-matched music before applying any mapping. Future work: internal coefficient fitting, automatic parameter sweeps, measured latency estimation, dedicated attack/release and transient metrics, CPU profiling and physical MPC comparison.
