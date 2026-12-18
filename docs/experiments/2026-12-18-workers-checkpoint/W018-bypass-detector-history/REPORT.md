# W018: MID history received during Bypass

The frozen reference-history-invariance hypothesis is rejected. IDX's post-exit normalized SIDE response changes when only the MID audio presented during Bypass changes. Five of nine fixed first64-tap history contrasts exceed the prospective0.001 normalized-gain floor plus propagated binary32 representation allowance. The largest difference is0.0162450373173, or0.000253828708082 outputSIDE at the known1/64 probe amplitude. The independent standard-library raw-reader audit reproduces every first64 contrast, allowance and gate exactly (maximum scalar/NumPy metric delta0).

This contradicts a complete hold or isolation of all relevant wet detector/audio state for these inputs. It does not identify detector state separately from wet audio-filter memory, nor prove the vendor's internal architecture. Invariance at this finite resolution would not have established an exact hold either.

Root alone captured the12 new48k streams once, after the worker source/schema/gates/model sources were frozen. Each1.9s program has the same quantized.25sin1k MID from.2 through1.6s, except while Bypassed.5..1.2s: the three fixed histories continue1k, become exact zero, or use equally quantized4k. All MID samples before Bypass and after exit are identical. Each history has one MID-only control and three otherwise identical first-ever SIDE1/64 impulses at exit+0,+48,+960frames. Threshold-42/Hard/ManualOutput-12/Speed1/Mix100/PriorityOff/Tilt0 remain fixed. No extra reset, priming or fitted timing was used.

| Probe offset (frames) | MID histories | Reference first64 peak contrast | Taps above frozen gate |
| --- | --- | ---: | ---: |
| 0 | continue1k / zero | 0.0002131462097 | 0 |
| 0 | continue1k / tone4k | 0.0003099441528 | 0 |
| 0 | zero / tone4k | 0.000138759613 | 0 |
| 48 | continue1k / zero | 0.0007655024529 | 0 |
| 48 | continue1k / tone4k | 0.002086639404 | 5 |
| 48 | zero / tone4k | 0.001783370972 | 5 |
| 960 | continue1k / zero | 0.001064419746 | 3 |
| 960 | continue1k / tone4k | 0.01624503732 | 20 |
| 960 | zero / tone4k | 0.01564121246 | 20 |

All three immediate-exit contrasts are below the prospective floor. Two of three+48 comparisons and all three+960 comparisons exceed it. The strongest guarded excess is0.015244918108. All nine longtail contrasts (tap64 through original stream end) stay below the same per-tap practical floor; this does not mean their kernels or energies are zero. Every original full stereo waveform and all declared windows remain in scoring:192records per model, including the named full aliases. No failing or clipped samples were omitted.

Exact currentE056 and rejectedW010 both show5/9 noninvariant first64 contrasts, with a different pair pattern and larger maximum0.024225473404. Their12 full outputs are bitexact to each other in this fixed-control study. Their identical full-stereo meanRR is0.0600824426469, meanABS0.00199431802941 and meanpeak0.0617624326842;24/192 full/named records are strict, and only1/9 first64 model/reference kernels is strict. The largest first64 kernel peak error is0.0379324257374. Sharing qualitative history sensitivity does not make either model an exact match or accept W010; its original canonical limiting/clipping rejection remains unchanged. No model or patch was created here.

All sourceMID32 uint32/MID64/SIDE64 guards, positive-zero canonicalization and.npy/.f32 identity checks pass. Reference and both model outputMID probe-minus-control peaks are7.45058059692e-9, below1e-8; reference pre-probe stereo differences are exactly zero. Root's mandatory cached validation is full uint32 exact, and all new normalized readbacks/finite/shape/API checks pass. Every reference SIDE response begins at original probe offset0, while actual reference/core API latency is0 at every control segment; no signal or host latency was fitted. Model blocks37 and128 are bitexact for all24 model streams, both in the preflight and the reference-analysis passes. Both unexpected-clipping conventions give zero for all12 streams. Original source/core-library hashes remain unchanged.

This completes one frozen mechanism experiment at one rate/control setting, now seen development data. It provides no candidate promotion, new independent fresh acceptance, audible identity, native387/ARM/state/UI/hardware result, or detector-only attribution. Only scalarJSON, source and pins remain in this lane; procedural schema audio was removed casewise on success and intentional failure, and model/kernel arrays existed only in memory. Root retains its separately authorized private captures. This worker made no reference-plugin calls and changed no Git, production source, SDK or device.

ORACLE-PROPOSAL-FREEZE.json preceded all model science and new capture; REFERENCE-EXECUTION-FREEZE.json pins the returned capture before reading its sample values. REFERENCE-RESULT.json retains every diagnostic and original window. INDEPENDENT-SCALAR-RAW-AUDIT.json adds an independent result check without changing the frozen analysis. There were no setup failures or scientific fallbacks. The descriptive feature-key suffix1e8 means a1e-8 threshold as stated in frozen code; the additive audit documents that naming ambiguity without changing any values or gates.
