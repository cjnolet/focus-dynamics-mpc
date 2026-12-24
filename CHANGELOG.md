# Release notes

## Unreleased

- Give Input and Output faders and meters the same -60 to +12 dB scale. Both
  gain controls still default to 0 dB; their handles align with the meter ticks.
- Apply the new gain limits to audio processing and Match. Recall older gain
  settings in dB, clamping values above +12 dB. Existing host automation uses
  normalized values, so review its gain movement after the range change.

## 1.2.0

First release under the **Focus DX** name. The MPC download uses the optimized
CPU profile already used by the current preview. The standard source-build
profile remains available; see [Build](docs/BUILD.md).

Version 1.1.0 was a development milestone and was not published as a release.

- Restore the Tilt shelf icons with native drawing and no icon bitmaps. Hide
  the Input/Output faders' dark tracks while retaining their handles and stereo
  meters. Keep the 0 dB reference lines solid above the meter layers, with the
  fader handles in front. The owner accepted these UI corrections on MPC XL
  running MPC OS 3.11.0.12; audio processing is unchanged.
- Add an opt-in approximate CPU profile shared by MPC/native and VST3 builds. Local native music workloads use 12–19% less elapsed time; MPC CPU/listening checks remain pending. Record bounded sound errors and retained strict failures.
- Verify zero added signal-onset delay in 252 native/VST3/core tests across four sample rates and Priority/Tilt/shape combinations. Device round-trip latency remains a separate measurement.

- Batch the fixed IIR analysis within each callback, retaining exact scalar idle/overlap handling and zero added latency. Local CPU findings and remaining hardware checks are in `docs/PERFORMANCE.md`.

- Reduce dynamic shelf coefficient cost with independent two-lane arithmetic and inline the analysis crossover path, preserving the tested audio arithmetic.
- Skip zero-input analysis only at an exact unchanged-state fixed point; retain evolving tails and bypass histories.
- Coalesce native meter host notifications near 15 Hz, preserving warning-color crossings and the exact floor.
- Add actual native FFT/capture counter checks for Spectrum Off/Freeze and fresh Live resumption.

The source version is named **Focus DX**. The published 1.0.0 files keep their
original names. Before testing a source build, follow the
[upgrade and rollback instructions](docs/INSTALL.md#updating-from-focus-dynamics-or-a-preview).

- Fixes eight native combined-control automation mismatches by sharing the
  control-history model with the matching experimental desktop build.
- Protects a newer Frequency request from feedback based on an older control context.
- Preserves partial-state Frequency recall and treats invalid program selections as no-ops.
- Keeps the one-page interface, moves header controls left, and removes the old
  Priority-profile caption.
- Replaces dynamic graph, knob, Tilt and meter/gain filmstrips with native MPC
  controls. Knob faces follow the host theme; parameter, touch-direction and
  Q-Link mappings are retained.
- Draws the spectrum as thin vertical bars with gaps, using native grid lines
  and text markings. Both traces average neighboring frequency bands for a smoother
  contour. Tilt and both gain faders have conventional visible caps.
- Adds native meter notches and yellow/orange/red warning zones near full scale,
  with L/R labels below the tracks. Centers the header controls while keeping
  the three Priority shape buttons together.
- Replaces the failed scalar-Plotter prototype with image-free native Meter caps
  and ColourBar fills. Makes gain/monitor bindings explicit and restores valid
  bindings for the native frequency/dB labels.
- Places native purple focus outlines behind editors so selected controls remain
  touchable. Enlarges Tilt’s track and touch area; removes misplaced knob halos.
- Uses range-based silence gates and native 1.5 dB meter segments, replacing the
  ineffective NonZero visibility gates and layered meter fills.
- Keeps gridlines visible in the unused output-spectrum area while leaving
  filled input/output bars solid above the grid.
- Removes glow from both spectra. Replaces the downward output masks with
  adjoining native rectangles bound directly to the post-DSP levels.
- Reduces spectrum averaging from five bands to three for clearer frequency
  detail. Raw FFT data and audio processing are unchanged.
- Clears both Live spectra completely at silence by publishing the exact
  display floor even when the last decay step is smaller than 0.5 dB.
- Frees spectrum analysis buffers when Spectrum is Off, saving about 1.19 MiB
  per instance. Live creates fresh buffers on the UI worker; Freeze retains
  the held display. Audio capture allocates and frees no memory.
- Removes 25 dynamic PNGs, replaces baked spectral markings with native drawing,
  and adds one tiny shared fader cap. One decoded RGBA8 copy of the artwork
  falls from 44.46 to 3.58 MiB, a 91.96% reduction. This is
  an artwork estimate; actual MPC RAM and the new interface still need hardware
  verification. Offline previews approximate the host's native appearance.
- Uses **Focus DX** casing, including the MPC title, and the canonical
  `freqheads/focus-dx-mpc` repository links.
- Consolidates user/developer documentation and shares reusable experiment
  infrastructure through pinned FreqHeads DSP Lab.

UID, ordered native parameter IDs, programs and saved-control formats are
preserved. Loading settings initializes the new Frequency history from the
recalled controls; it does not continue every private processing history.

The latest [validation](docs/VALIDATION.md) records the software cohorts and
their limits. The focused MPC UI checks above do not establish an exact
1.2.0 release hardware test, universal device CPU results or listening acceptance.

## 1.0.0 — published

First stable MPC release under the name **Focus Dynamics**:

- Causal spectral dynamics with zero added plugin buffering latency.
- Single-page FreqHeads interface, four programs and Q-Link mappings.
- Priority Bell/shelf display corrections, graph clipping and gain controls.
- ARM32 and ARM64 packages with MIT and third-party notices.

The owner verified the exact release on **MPC XL, OS 3.11.0.12**, including audio,
Priority extremes, settings and project recall. That hardware result applies to
1.0.0. The [download](https://github.com/freqheads/focus-dx-mpc/releases/tag/v1.0.0)
and its five published assets are unchanged.

Earlier 0.x versions were development checkpoints. Their useful findings and
rejections are summarized in [Experiment history](docs/EXPERIMENTS.md), with
links to the original reports.
