# W090: both envelope coefficients rounded on E056

**Rejected.** The exact historical `nearest_public_normalized` law was applied to both attack and release table selection on the accepted E056 shelf. The fixed26 Speed target plus default19 union completed44 streams; the candidate failed the primary target and protected regression gates. No fallback or full248 run followed.

| Mean over26 Speed streams | Baseline E056 | Candidate |
| --- | ---: | ---: |
| absolute_rms | 0.0156880061908 | 0.0158214567969 |
| relative_rms | 0.227433776201 | 0.229434590734 |
| peak_error | 0.140219609611 | 0.141463498657 |

The predeclared target required at least1% improvement in both ABS and RR, with nonincreasing peak. There are64 material records across9 streams, zero strict losses, zero unexpected clipping-count increases at either0.989999 or0.99, and zero invalid streams. Aliases remain counted as original records, rather than independent physical failures. All178 positive-delta records are retained in `POSITIVE-DELTAS.json`.

The44-stream panel means also worsen: ABS 0.0240491987649 → 0.0241296088157, RR 0.177609611996 → 0.178804494744, peak 0.277789451584 → 0.278524466515. Full root/nested248 means remain unmeasured because qualification failed.

The law reconstructs binary32 normalized Speed from binary32 physical Speed using log/exp, then selects `clamp(floor(physical+.5),1,400)-1` for both existing tables. This exactly matches the old law, including nominal1.5→1.4999999854719226 and the below-half2.5/3.5 roundtrips. Original public p.speed and desiredSpeed cache are unchanged. No tie epsilon, calibration, model adjustment, source transplant, output alignment or audio FIFO was used. Only `setDesiredSpeed` differs; E056 shelf and all other headers remain unchanged.

W088 supports nearest1ms reference plateaus within its tested1–4ms range; it does not establish this whole-domain coefficient law. The old main14090 rejection with three101302-sample clipbursts remains valid. E056 prevents those bursts in this new panel, but rounding still worsens waveform matching. Release behavior above5ms remains an unverified assumption; no alternative was tested after failure.

Engineering passes:76,800 integer coefficient comparisons;246,588 finite/index/cache domain checks across six rates;180 synthetic block/reset comparisons at44.1/48/96k; nine neutral/bypass/active first-signal checks atframe37 with API latency0. Own hidden baseline CAPI reproduces all26 cached full outputs and182 scalar records exactly. 23 actual integer-control panel outputs equal cached E056 by raw SHA256. Baseline and candidate libraries each export exactly the five intended C ABI symbols. First-signal/API latency is separate from causal envelope/filter phase.

Coverage:44 full +975 original named +2 supplemental prefixes =1021 scalar records. Candidate audio was discarded casewise; zero dense candidate arrays or new reference calls. All748 plan pins remain unchanged. A pre-freeze missing libc++ include path was corrected, and its original compiler logs are retained in `SETUP-CORRECTION.json`. No science setup failure occurred.

This is a failed seen-development experiment. Fresh reference, actual387/native/ARM/state/UI/hardware/listening acceptance were not run. `science/RESULT.json` retains the common scorer outcome; root `RESULT.json` consolidates actual coverage, and `SCALAR-REPORT-AUDIT.json` independently implements only scalar guard/mean reporting. It is not an independent human review. No production checkout, Git state or device changed. Root main a880 includes newer5315 QuickMatch work; never overwrite it with this epoch header.
