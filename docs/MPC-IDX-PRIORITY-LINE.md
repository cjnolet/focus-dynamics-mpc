# MPC Priority line matched to IDX Live

The previous view plotted normalized detector thresholds on a +/-48 dB axis. It made the line move much less than the bullseye and shifted the opposite range. An earlier version forced the curve through the bullseye with an artificial offset. Controlled public-editor captures reject both representations as IDX Live's visible line.

The current line uses the raw 34-point Priority/Tilt magnitude profile, converted to dB and interpolated over log frequency. It applies no detector normalization or handle anchor. Bell gain moves the profile up or down; shelves retain their opposite tail near zero when Tilt is zero, including the kernel's small resonances. Shelves and Tilt need not pass through the control point. Priority Off removes the shaped band while Tilt remains active. The engine's 55 Hz corner floor is retained.

The +/-18 dB view encodes out-of-range curve centers into two transparent filmstrip sentinel frames. An explicit visibility condition also hides those columns. Opaque background crops cover the top and bottom plot gutters after the curve is drawn and before the bullseye. Unique curve asset filenames separate this preview from earlier textures; a stale-cache cause has not been established. Interior frames preserve the physical dB scale, and existing monitor IDs and ranges are retained. The line is a control profile, not output EQ, normalized detector thresholds or live gain reduction. Actual dynamics still applies shared normalization across bands; this display update does not change audio processing.

Left dB ticks are baked into the background. The previous opaque custom component covered the old labels and used an unbound data model for replacements, a compatibility risk the desktop renderer did not exercise. The precise MPC cause remains unconfirmed. The new ticks do not depend on data binding. The extra right dB scale and the upper Priority/Tilt and Priority-gain axis captions are removed at the owner's request. The main Priority gain control/readout remains.

| Public-editor comparison | Result |
|---|---|
| Captures / unique requested settings | 61 / 55 |
| Unambiguous captures / unique settings | 58 / 52 |
| Visible, unoccluded columns scored | 26,398 |
| Accepted model | Raw 34-point dB interpolation over log frequency |
| Maximum trace error | 0.910515 pixels |
| Worst per-capture RMS trace error | 0.365518 pixels |
| Pooled RMS trace error | 0.173870 pixels |
| Required per-capture gates | Maximum <=1 pixel and RMS <=0.5 pixel |
| Repeat pairs | Six curve traces identical |

One global widget-coordinate calibration, derived from marker positions rather than curve fitting, was used for every model and capture. There were no per-case offsets, gain fits or parameter adjustments. Magnitude interpolation, continuous evaluation, normalized thresholds and handle anchoring failed the same gates. Bell +12 dB at requested 20/55 Hz and Low-Shelf -12 dB at 20/55 Hz produced identical observed traces over their common visible columns. Priority Off with stored Low-Shelf +12 dB/Tilt +6 dB matched the Tilt-only trace.

Three negative 20 kHz requests had conflicting state: public frequency readbacks showed 20 Hz while the visible node remained at 20 kHz. Those captures remain ambiguous and are excluded from strict model qualification; neither frequency is claimed jointly validated. All 61 captures and original readbacks are retained privately. No reference audio was retained, and vendor screenshots/traces are not included in this repository.

The analysis retains its initial failures and corrections: static frequency text contaminated the first trace extractor, the earlier vertical scale estimate was superseded by independent marker geometry, and a uniform one-pixel antialias halo around static labels removed one boundary-text artifact. These corrections apply uniformly; the model, parameters and error gates were not tuned per case.

FOCUS retains its 20 Hz to 20 kHz chart and existing XY mapping. The reference's visible chart spans a different frequency interval; this qualifies the response in physical Hz/dB rather than cloning the entire UI raster. The first installed correction held the edge value below the first raw sample near 49.148 Hz. The owner reported that this made a Bell at 50 Hz and below look like a shelf, and that the purple curve crossed the plot at extreme shelf gains. The follow-up removes the artificial flat segment: below the first raw sample only, it evaluates the same six-stage response at each display frequency, retaining the 55 Hz corner floor and float-stage/product rounding. This inferred physical continuation is not directly qualified by reference images. The sampled dB/log-frequency path at and above the first sample is unchanged. Finite static-capture agreement does not prove every drag history or render size, nor audio or complete sonic identity.

The current source includes owned core/profile, native publication and skin-geometry regression tests. Build, native adapter and package evidence is summarized in [the sanitized measurement record](measurements/2026-12-20-mpc-priority-line.json). UID FQsg, FreqHeads, 387 ordered parameters, four programs, ordinary state v2/8944 bytes and the existing latency contract are preserved. Optional state extensions remain supported as before.

The follow-up passes 18 configured test targets, eight geometry tests, eight existing skin tests, 96 bit-exact native/core audio comparisons, 19 host checks and three ASan/UBSan targets. Native, ARM32 and ARM64 builds pass. In 58 actual-native getter/state captures and renders, 9,972 in-view and 700 clipped columns pass desktop geometry checks, including 9,912 unobscured stroke columns; the opaque gutters match the background exactly. An additional exact-array diagnostic for tilted Priority Off fails within the unchanged publisher's small update deadband (at most 0.0093 display pixels across the captured histories); all points pass the existing publication-error bound. This remains recorded rather than being described as bit-exact UI output.

The first corrected preview was installed and its 54 runtime files read back exactly; the owner then reported the low-Bell and purple-overflow defects above. The follow-up adds the continuation, visibility guards and opaque gutters. Desktop rendering clips entries independently, so its success does not prove that the MPC overflow is fixed. This follow-up has now been installed with fresh saved-project/restart approval. All 56 runtime files read back exactly and the MPC app restarted successfully. The owner accepted this 0.5.5 preview and requested release 1.0.0. Versioned release-artifact checks are recorded separately; this document retains the preview evidence.
