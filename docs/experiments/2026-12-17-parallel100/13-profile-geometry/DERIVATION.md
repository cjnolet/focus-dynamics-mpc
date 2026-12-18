# Prospective profile geometry experiments E061–E065

These five new models share the exact E056 shelf source, SHA256 `246d65f2d460598b68a025e077ae5f8a7fe1a1140d962c2815d81b1e41a685ef`. E056 passes seen development and remains research pending fresh/root/native acceptance. None of the models adds signal delay or an audio FIFO. Public main `f0ac24a` remains normative. The 20 panel inputs and eight D06 E028 captures are all seen development.

Prior `parallel20b/17-exact-curve` evaluates the same empirical Gaussian analytically; E054 increases curve precision. These do not test different shape families or curve-control smoothing. The candidates here alter only the specified curve rule plus the common E056 shelf. They do not replace detector, threshold, Knee, Auto Gain, Output, Mix or limiter laws.

Let x be the existing approximate log2 frequency offset minus the represented −0.618470812487771f shift, sigma=1.0758604549990405, h=sigma sqrt(2 ln2), and g=priority times represented .9741608787921046f. The old Bell is g exp(−x²/(2 sigma²)), represented by the existing float LUT. Models E061–64 compute their new raw dB shape and subtract that exact old represented raw shape. If delta is this difference, use delta'[b]=delta[b]−(1−t)delta[0]−t delta[15], t=b/15. Frequency bands are evenly spaced in log2, so t is normalized log frequency. Add delta' before the original final amplitude conversion, leaving the original empirical power normalization unchanged. Thus both normalized endpoint amplitudes retain their original exact code path, Priority Off retains its original curve, and Tilt is untouched. No frequency/case/sample dependent model selection occurs.

E061: analog RBJ peaking magnitude, r=2^x, u=r−1/r, Q=1/(2 sinh(h ln2)), A=10^(g/40), shape=10 log10[(u²+A²/Q²)/(u²+1/(A²Q²))]. Its center is g and its infinitesimal-gain half height occurs at |x|=h. This tests a conventional resonant Bell against the empirical Gaussian without fitting audio.

E062: shape=g sech²[x/(sqrt(2)sigma)]. Its center and second derivative at x0 match the Gaussian; its tails differ. This tests local curvature against global Gaussian tails.

E063: shape=g/[1+(x/h)²]. Center and half height match the Gaussian. This tests slower Lorentz tails, rather than another sigma value.

E064: begin with E062 delta', then project its interior along psi(t)=4t(1−t): delta''=delta'−psi sum(delta')/sum(psi). This preserves both endpoints and the mean dB curve across16bands. It tests whether curve redistribution needs a global threshold budget while preserving endpoint anchors. It is a control-only constraint, not an output loudness/gain fit.

E065: retain all original shapes and normalization, but split curveAmplitude from curveTarget; reset both to unity and update current amplitude toward target each sample using the existing controlSmoothing=1−exp[−1/(sr*.020)]. All profile changes, including Priority Off and Tilt, use this same causal one-pole from the event sample. This tests shared control timing rather than instantaneous curve replacement; signal onset and API latency are measured separately.

All five models, sources, builds, data/order and gates freeze together before any model-test outputs. Complete the fixed20 canonical panel, eight D06 profile streams and both11s no-QuickMatch streams even on finite sonic failure. Complete all224 only for qualifiers. Endpoint preservation is an engineering property, not a waveform/reference acceptance result. Profile oracle tolerance allows original LUT/float arithmetic; strict audio gates remain RR AND peak <=1e-4 and all unchanged regression rules. No listening/audible identity claim is supported.
