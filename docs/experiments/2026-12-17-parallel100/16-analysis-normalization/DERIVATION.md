# Five analytic analysis normalizations

All five use exact E056 shelf state handling with current main f0 analysis topology, Priority/Tilt curve, gain law, final gain/Mix/ceiling and native wrapper. They address different normalization assumptions. They are competing research hypotheses, not claims about Waves internals.

E076 requires each detector's transfer magnitude at its declared physical band center to equal one. The current analog-to-bandpass transformation has a warped peak that need not equal that physical center. The multiplier is the inverse of that actual magnitude. This differs from earlier changes to prewarping, poles, bandwidth or filter order.

E077 requires each filter to pass the same white-noise power as an ideal rectangular band at its existing physical edges. Its multiplier is sqrt(ideal width / integrated actual squared magnitude). This compensates the filter skirts through an energy criterion rather than altering poles or sweeping detectorScale.

E078 requires the squared sum of all analysis magnitudes at each declared center to equal one after that center's scalar correction. Its multiplier is inverse sqrt of the original whole-bank squared response there. This tests overlap compensation, whereas E076 calibrates one band's own center response and E077 calibrates integrated noise energy.

E079 changes no detector amplitude. It evaluates the power-weighted geometric frequency centroid of each actual filter and uses that frequency in the existing max(1,sqrt(500/f)) attack/release timeFactor. The centroid is exp(integral log(f)|H|² / integral |H|²). Existing Speed tables, coefficient interpolation and envelope law are retained. This tests physical support versus nominal frequency for the already frequency-dependent time law; there is no fitted tau.

E080 projects each causal analysis vector onto the instantaneous MID energy sphere: u_b=v_b*abs(MID)/sqrt(sum v_j²). The all-zero vector remains zero. This enforces sum u_b²=MID², then applies the unchanged detectorScale and envelope. It is a nonlinear whole-bank energy allocation hypothesis. It does not add audio delay, a FIFO, Hilbert lookahead or extra priming. Filter phase and ringing may make this assumption fail; that is the purpose of the experiment.

Disabled analysis bands remain disabled, with scale one and nominal centroid. E076/E078 evaluate physical centers clamped at .499*sampleRate. E077 uses upper edge min(original upper,Nyquist), preserving the stated ideal-band interpretation even where the original analysis falls back to a high pass.

The added frequencyResponse method evaluates the existing stored SVF state matrix, not a new audio realization. The independent oracle reconstructs the original analog Butterworth transfer and evaluates it on the bilinear frequency axis. Source integration uses fixed 64-point Gauss-Legendre quadrature on frequency-only dyadic knots and band edges; the oracle uses adaptive SciPy QUADPACK. Quadrature nodes are mathematical constants, independent of audio or reference outputs.

All five models and the complete fixed protocol are frozen together before any engineering or waveform outcome. Previous RMS/log/dual/gain envelopes, prewarp/order/bandwidth trials, and their failures are different models and remain unchanged. No per-case gain, time, phase or control request is fitted.
