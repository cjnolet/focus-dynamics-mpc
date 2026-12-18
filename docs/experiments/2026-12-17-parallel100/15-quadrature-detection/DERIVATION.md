# Causal quadrature detector hypotheses E071–E075

The existing detector rectifies a signed output of each fixed analysis band, then applies a switched attack/release one-pole envelope. Earlier batches tried scalar RMS, logarithmic, diode, cascaded/parallel envelope and gain-ballistic laws. Worker14 tried integration rules for the same scalar forcing. These five candidates instead change the phase information available to the rectifier while keeping the analysis filter and original envelope coefficients unchanged.

For four candidates, a first-order allpass processes only the detector sample y. With wc=2*pi*fc/sr, a=(tan(wc/2)-1)/(tan(wc/2)+1), H(z)=(a+z^-1)/(1+a*z^-1) has unit magnitude and phase -pi/2 at the pre-existing band center fc. Implementation q=a*y+s, s=y-a*q uses one causal state and no audio-path queue. Centers use the original represented binary32 band frequencies; the existing analysis safety convention clamps them to [1,.499*sr] for defined sin/tan at unusual low sample rates. No center or coefficient is fitted to audio.

The candidate observables are:

- E071: I=(2/pi)*sqrt(y*y+q*q), circular quadrature amplitude.
- E072: I=(abs(y)+abs(q))/2, two equally weighted rectified phases.
- E073: I=max(abs(y),abs(q))/sqrt(2), a Chebyshev amplitude observable.
- E074: I=(abs(y)+abs(q)+abs((y+q)/sqrt(2))+abs((q-y)/sqrt(2)))/4, four equally spaced rectified phases.
- E075: q=(y_previous-cos(wc)*y)/sin(wc); I=(2/pi)*sqrt(y*y+q*q). This two-sample sinusoidal identity is exact at fc without allpass settling, but can amplify off-center noise and transients. It stores detector history only.

For a sinusoid y=A*sin(theta), q=-A*cos(theta) at the represented center, each observable has period average 2*A/pi, matching the average of the original absolute sinusoid. E071/E075 are constant over phase. E072/E073/E074 have different residual ripple and extrema, so they are distinct fixed rectification hypotheses, not a coefficient sweep. This normalization does not ensure unchanged DC, transient, broadband or switched-envelope behavior; the fixed panel measures those differences without retuning. No exact unity-at-DC requirement is introduced.

All five multiply I by the original detectorScale and feed the original amplitude-domain envelope with its unchanged instantaneous-versus-old A/R branch and original interpolation tables. Every candidate uses the exact frozen E056 shelf state policy. That foundation is not production. The source archive retains all 387 native IDs, state and manufacturer metadata; only the dynamics detector calls, new companion header and inherited E056 shelf differ from main.

Engineering is prospective: finite/nonnegative observable over five rates and all16 band centers, constant steps/silence/pseudorandom signs, exact reset, an independent70-digit Decimal norm/state oracle with represented coefficients, a complete-cycle sinusoid mean check, and original-core block/reset/API/onset tests normally and with ASan/UBSan. The sinusoid's discarded settling belongs only to that isolated engineering check, never to any reference comparison. Audio comparisons retain every original input and output frame, raw128/event boundaries, all original named windows and both supplemental startup aliases.

The complete fixed Common8 panel and two11-second no-Quick-Match fixtures run for every finite model even after a sonic failure. Full224 is conditional on unchanged main strict/material/clipping/count/mean gates and engineering passing. E056 comparisons are separate diagnostics, never substituted for main. There are no new Waves loads, fitted gain/time/phase/alignment, resampling, added audio FIFO, device actions or production edits. Signal onset/API latency are measured independently from detector phase and control response. No listening or vendor-architecture conclusion follows from the tests.
