# Build and test

## Supported development target

The portable C++17 DSP core targets desktop Linux/macOS for initial development. Native MPC ARM32/ARM64 builds are planned but not implemented. A C++17 compiler, CMake 3.16+ and Git are required. On macOS install Xcode command line tools; on Linux install your distribution's compiler and CMake packages.

```sh
git clone https://github.com/cjnolet/focus-dynamics-mpc.git
cd focus-dynamics-mpc
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
c++ -O3 -std=c++17 -Iinclude tools/render.cpp -o focus_render
```

The CMake build creates a smoke-test executable; the separate compiler command builds the raw PCM renderer. GitHub Actions is configured for Linux/macOS. Check actual CI results before relying on a build.

## Render a WAV locally

Install Python 3 and the comparison dependencies (see COMPARISON.md). Generate probes using python tools/compare.py generate. The following example renders one stereo 48 kHz float32 probe using the compiled core:
```python
from scipy.io import wavfile
import numpy as np
import subprocess
sr, x = wavfile.read("measurements/input/tone_1000_-12.wav")
assert x.ndim == 2 and x.shape[1] == 2 and x.dtype == np.float32
args = ["./focus_render", str(sr), "0.35", "0", "0", "0", "0", "1"]
raw = subprocess.run(args, input=x.astype("<f4").tobytes(),
                     stdout=subprocess.PIPE, check=True).stdout
y = np.frombuffer(raw, dtype="<f4").reshape(-1, 2)
assert y.shape == x.shape and np.isfinite(y).all()
wavfile.write("focus-output.wav", sr, y)
```
Renderer arguments: sample rate, amount (0–1), tilt (-1–1), hard (0/1), input dB, output dB, mix (0–1). Delta is available in the C++ API but not exposed by this renderer.

## Native build roadmap

A native adapter must be implemented against a verified MPC SDK/Open MPC host ABI, with parameter/state mapping, UI assets, synchronized meters and target-specific toolchains. Follow the SDK's validation and packaging requirements before publishing any binary. Do not treat the desktop executable as an MPC plugin.

See [installation](INSTALL.md) for current restrictions.
