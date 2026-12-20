# Focus Dynamics 1.0.0

The first stable MPC release combines the causal spectral-dynamics engine with the single-page FreqHeads UI. It retains the sample-exact desktop experiment in source behind its existing opt-in flag; that desktop path is not enabled in the MPC package.

## Included

- Frequency-selective compression, Priority Bell/Low-Shelf/High-Shelf, independent Tilt, Speed, Knee, Auto Gain, Quick Match, Output and Mix.
- Threshold dial increases compression clockwise; Speed defaults to 10 ms and increases milliseconds clockwise.
- Larger touch targets and precise readouts, stereo meter gain handles, spectra Off/Live/Freeze, four Q-Link groups and four starting presets.
- Corrected Priority profile without detector-normalization shift or artificial bullseye anchor; left dB ticks, low-frequency continuation and clipping safeguards for extreme shelves.
- Native/ARM32/ARM64 builds, MIT source license and preserved third-party notices.

## Compatibility and verification

Native UID FQsg, manufacturer FreqHeads, 387 ordered parameter IDs, four programs, state v2 and the zero fixed-latency contract are preserved. Only release identity changes from the owner-accepted 0.5.5 display preview; versioned package, state and audio checks are recorded separately.

The accepted preview passed native/ARM builds, 18 configured tests, 96 bit-exact native/core comparisons, 19 host checks, three sanitizer targets and 58 native graph-state captures/renders. The owner accepted the installed preview on MPC XL. These finite results do not certify universal or audible identity with IDX Live. Gen1, MPC Sample hardware, measured MPC CPU and device roundtrip latency are unverified.

The visual profile is a control weighting before shared detector normalization; it is not output EQ or live gain reduction. Focus's 20–49 Hz extension is inferred from the same physical response because the reference graph does not show that interval. A tiny inherited display-publication deadband remains recorded in the [Priority-line evidence](MPC-IDX-PRIORITY-LINE.md).

See [installation](INSTALL.md), [controls](USER_GUIDE.md), [build instructions](BUILD.md) and [matching history](EXPERIMENTAL-IDX-LIVE-H100.md).

The exact 1.0.0 package was installed on MPC XL (Gen2), firmware 3.11.0.12; all 56 runtime files were read back byte-for-byte and the app restarted with saved-project approval. The owner then confirmed 1.0.0 hardware verification passed. The [release validation record](measurements/2026-12-20-release-1.0.0.json) includes package hashes, state/audio checks and the six disclosed tall-filmstrip warnings per catalog archive.
