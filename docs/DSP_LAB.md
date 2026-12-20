# Focus DX experiment tools and DSP Lab

[FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab) provides the shared
experiment infrastructure for the FreqHeads plugins. Its
[user guide](https://github.com/freqheads/dsp-lab/blob/main/docs/USAGE.md),
[build/install guide](https://github.com/freqheads/dsp-lab/blob/main/docs/BUILD_INSTALL.md),
and [developer guide](https://github.com/freqheads/dsp-lab/blob/main/docs/DEVELOPING.md)
explain the common tools and how to contribute.

## Install the experiment tools

Run these commands from this repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dsp-lab.txt
python -m dsp_lab --version
```

Use `.venv\Scripts\Activate.ps1` to activate on Windows. Use this same Python
for tests and experiments. The requirements file pins a full DSP Lab commit;
updating shared `main` does not change a capture's selected implementation.
DSP Lab itself requires no C++ build. Native renderers still use this plugin's
own compiler/SDK instructions. Released MPC/DAW plugin installation does not
require DSP Lab.

## Existing commands

```sh
python tools/compare.py generate --inputs measurements/input --probe noise
python -m unittest discover -s tests -p 'test_*.py' -v
python tools/check_no_audio.py
```

For CMake tests, select the environment containing DSP Lab:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DPython3_EXECUTABLE="$(command -v python)"
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

Install `python -m pip install -r tools/requirements.txt` before hosting a
licensed reference or desktop VST3. Existing `tools/compare.py` commands retain
IDX settings, enum spaces, pre-roll, calibration rules, holdout selection, and
latency treatment. DSP Lab supplies parameterized signal/metric primitives, WAV policy,
native float32 transport, host loading, hashes, and temporary audio handling.
Focus keeps its probe recipes, objective settings, and all plugin-specific tests here. Its generic compare command is a different metric; it does not
replace the existing Focus fitting objective or prove reference equivalence.

See [build instructions](BUILD.md) for renderer and MPC SDK setup. The simulator
adapter still owns the plugin's volatile meter/graph parameter identities.

## Reproducibility and contributing

Keep generated audio local and record capture settings, input/reference/native
binary hashes, source commits, rate/block, reset, and latency behavior. Existing
archived experiments remain associated with their original source revisions.
Do not replace old evidence when upgrading the tooling.

Reusable host, I/O, signal/metric primitives, scheduling, provenance, or inspection improvements
belong in DSP Lab. Plugin DSP, parameter semantics, and acceptance criteria
belong here. Validate a shared change, publish its commit, then update
`requirements-dsp-lab.txt` and run the affected tests. The DSP Lab developer
guide describes this process.
