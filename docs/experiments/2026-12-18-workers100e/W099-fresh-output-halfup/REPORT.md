# W099: prospective four-rate Output half-up qualification

**REJECT_FRESH_FIXED_HALFUP.** The exact frozen W094 law fails37 of100 fresh common stereo records, and its whole-stream error exceeds the continuous negative control at every rate. No retune, alternative law, retry or fallback followed the result. W094's seen-cache/common/full248 qualification and W096's conditional cached target-bin evidence remain valid in their original scopes; this fresh failure blocks promoting their candidate to production.

The pre-output plan fixes four3second pure-SIDE streams at44.1/48/96/192kHz, with12 signed exact-half and nearby biased physical Output values. Threshold0, Manual, Mix100 and PriorityOff isolate Output. The candidate remains `Q=f32(.1*floor(double(f32(p*10.f))+.5))` after clamping. The original source amplitude table, unity gain reset and double20ms event-sample recurrence are unchanged. There is no added delay, staging, gain/time/phase fit, alignment or reference-selected parameter.

| Rate | Full relative RMS | Full peak error | Common misses | Historical stronger misses |
| --- | ---: | ---: | ---: | ---: |
| 44100 | 0.009598761265 | 0.0004185028374 | 9 / 25 | 9 / 25 |
| 48000 | 0.009599251614 | 0.0004185251892 | 9 / 25 | 9 / 25 |
| 96000 | 0.009594499062 | 0.0004187561572 | 9 / 25 | 9 / 25 |
| 192000 | 0.009591800067 | 0.0004192329943 | 10 / 25 | 14 / 25 |

The prospectively frozen common gates require RR≤1e−4 and peak≤1e−4 in every full/segment-all/last50ms stereo window, plus each continuous full RR exceeding1e−4 and ten times the candidate. These fail. The earlier stronger peak≤1e−6 classification is retained as a diagnostic:41/100 miss, rather than37/100 under the common gate. Original W062 and W094 stronger failures are unchanged.

At every rate, settled records fail at actual−11.2501001358dB (candidate−11.3), +2.2501001358dB (candidate+2.3), and+13.3499994278dB (candidate+13.4), with relative RMS about1.14–1.16%. Segment-all failures at following controls retain the same causal history. At192kHz the initial−26.25dB all-window record also exceeds RR1e−4 (RR0.0001227608), while its peak is only7.10e−7. All original samples and transition histories remain included. The near-half controls are deliberately consecutive; their failures raise a future control-history/deadband identification question without proving such an internal algorithm. The high positive near-half also leaves ordinal precision unresolved. No post-result target fit or corrected waveform was produced.

Root performed exactly one cached uint32-exact validation and four once-only reference acquisitions. Installed component identity, every normalized readback, all API latency reports, zero input-relative onset, finite samples, headroom and generated-input hashes pass. Existing host source accepts arbitrary double sample rate; the metadata schema explicitly admits44.1/192kHz while retaining every other check and leaving actual capture payloads unchanged. Input files are generated and cleaned casewise; only root-owned licensed reference captures remain private.

Before capture, engineering compares1,140,300 frames from the exact W094 core against an independently written amplitude-table/recurrence predictor: all bits match. At all four rates,1/37/512-frame1024-prefix partitions and fresh reset replay match;48 independent bipolar Output reconstructions pass. A separately frozen standard-library scalar auditor reconstructs all900 model/projection classifications,100 primary windows and the rejection. It is a same-worker audit, not a second reviewer or fresh independent replay.

An initial parent status message miscounted failures as33; it was immediately corrected to37 (9+9+9+10) from the saved audit before this report or seal. COMMUNICATION-COUNT-CORRECTION.json records the correction. Scientific artifacts and gates were never changed.

This experiment writes no production/Git/device source, loads no vendor plugin itself and saves no candidate audio. It does not identify active dynamics, Auto Gain ordering, partial Mix, limiting, exact internal arithmetic, audible equality or MPC CPU behavior. Current-main QuickMatch,387-parameter native, ARM and state compatibility are separate; this candidate must not replace main's header or wrapper.
