# IDX behavior and workflow acceptance

Current priority is lower latency, following the user's instruction not to copy standard IDX's delay. The reference is now the installed **IDX LIVE Intelligent Dynamics Stereo** component. It shares the same twelve audio-control names, units, ranges and defaults. Matching that inventory does not establish identical sound, normalized host curves or visual workflow.

The user's [walkthrough link at 4:27](https://www.youtube.com/watch?v=c0GnjVWbz8M&t=267) remains workflow context. Its transcript was unavailable; exact speech and demonstrations were not verified. Waves' [official user guide](https://assets.wavescdn.com/pdf/plugins/idx-intelligent-dynamics.pdf) corroborates the broad control descriptions. Installed-component measurements govern the actual latency/routing target.

| Area | Acceptance and current status |
|---|---|
| Latency | Zero added signal latency, measured independently of control/envelope timing. Causal core, actual native and signed VST3 checks pass. Frequency-dependent filter phase is measured separately. No fixed offset is inserted for waveform matching. |
| Threshold / spectral processing | Zero gives neutral dynamic attenuation; lower values increase frequency-selective reduction. The causal analysis/EQ works, with finite transient and neighboring-band differences. |
| Priority / Tilt | Preserve frequency, gain, Bell/Lo-Shelf/Hi-Shelf, enable and direction. All controls remain; fresh cases include all shapes and Tilt. Exact joint curves remain approximate. |
| Speed / Knee | Preserve physical units, coupled attack/release and Hard/Soft behavior. Fresh tests cover both knees and several speeds; fast Hard transients remain a gap. |
| Auto Gain | Separate threshold-dependent makeup from Quick Match. Existing law matches all four Live development pairs; this does not promise exact input/output loudness equality. |
| Quick Match | One click changes Output for an input-level A/B. Actual native 0.5.0 passes all ten full-wet below-limiting cases within 0.00137 dB. Partial Mix and clipping can require further clicks or prevent a match. Exact Live reference action/window and signed visual feedback remain unverified. |
| Mix / Output / guard | Direct 20 ms smoothing, wet gain before Mix, final ±0.99 guard. Three fresh isolated streams pass strict full/event checks. Over-unity Bypass/Mix 0 is bit-exact. |
| Bypass | Initial dry start with zero common delay, smooth transitions and final guard. Quiet 10/20 ms transition observations and fresh mixed/range tests pass their stated gates; arbitrary switching histories are not certified. |
| State / MPC | FreqHeads, UID FQsg, 13 native IDs/order, four programs and 239-byte version-2 state remain. All local formats build; actual project recall and CPU on an MPC remain untested. |
| Desktop UI | Generic controls and Quick Match action remain. Spectrum/reduction graphs, draggable Priority handle and live signed white/purple Quick Match feedback are still absent. |

Use raw unshifted output for new latency checks. When comparing the old 0.4.2 engine, remove only its declared delay from that comparator. Never insert a copied signal delay, optimize alignment per case, fit arbitrary gain, alter requested reference settings or omit failures. Strict waveform identity needs both relative RMS and peak error at most 1e-4. All eight new active cases still fail that gate despite lower mean errors.

The earlier Standard-IDX GUI feasibility attempt exposed no usable Quick Match public action/accessibility control, and macOS denied window capture. That denial was respected. Exact reference Quick Match remains unverified; the new functional audit is of Focus itself.

See [the current latency/engine report](LOW-LATENCY-0.5.0.md) and [independent fresh validation](LIVE-INDEPENDENT-VALIDATION-0.5.0.md). Historical Standard reports are retained as dated evidence, not current Live acceptance results.
