# W089: attack-only public Speed rounding on E056

**Rejected.** The single frozen attack-only rounding law completed the original 26 Speed streams plus the default regression panel (44 unique streams). Its designated mean errors increase, and 74 material regression records occur across nine streams. All 73 baseline strict records remain strict; there are no clipping-count increases or nonfinite outputs. The old three 101,302-sample clipping bursts do not recur. No correction is eligible for promotion.

| Primary 26 full-stream mean | E056 baseline | Attack-only rounded | Change |
| --- | ---: | ---: | ---: |
| Absolute RMS error | 0.015688006191 | 0.015821456797 | +0.851% |
| Relative RMS error | 0.227433776201 | 0.229434590734 | +0.880% |
| Peak error | 0.140219609611 | 0.141463498657 | +0.887% |

The prospective target required at least 1% lower mean ABS **and** RR, with nonincreasing mean peak. Panel means also increase. The 74 material records comprise 44 records among eight original Speed streams and 30 records in `guard-auto-soft-r192000`. All 195 positive-delta records remain in the evidence. Existing clipping in four guard streams is retained and reported; clipping never increases.

The exact old `nearest_public_normalized` reconstruction is reused only for attack selection:

```cpp
n = double(float(log(double(value)) / log(400.)));
s = exp(n * log(400.));
k = size_t(clamp(floor(s + .5), 1., 400.)) - 1;
attackCoeff[b] = attackTable[b][k];
```

Release retains the original binary32 physical-value linear table interpolation. Physical `p.speed`, `desiredSpeed` caching, coefficient tables and all seven other current E056 headers remain unchanged. No old header or shelf implementation was copied. This isolates quantization interacting with the accepted state fix; old parallel10 rounded both branches on unstable pre-E056 shelves. W090 owns the separate both-branch law.

The input is a binary32 physical Speed; `log` and `exp` use binary64, with an explicit binary32 public-normalized roundtrip. On this platform, physical 1.5, 2.5 and 3.5 reconstruct just below half and select 1, 2 and 3 ms. The mapping uses the original law without a tie offset or fitted time constant. Eight scalar examples agree exactly with a separate Python reconstruction. This does not establish the vendor's universal exact-tie behavior or a law beyond W088's observed 1–4 ms range, where the current release floor is 10 ms.

W088's observed vendor plateaus remain valid identification evidence. This candidate reproduces a concrete 1/1.499 ms plateau but makes its model error worse: Hard 48 kHz q1.499 full RR rises from 0.25934444 to the inaccurate integer-1 anchor's 0.28548934. An observed reference plateau alone therefore does not qualify this rounding patch.

The pre-output plan is `PLAN-FREEZE.json`, SHA-256 `9823b7d88ed81797dbe587d93fc56aa7635c13d0b6ead9806fd59a8d7ef1dba8`. Before candidate scoring, the locally compiled unchanged E056 library reproduces **all 26** accepted baseline arrays uint32-exactly and reproduces every original scalar record exactly. Both baseline and candidate hide C++ symbols and export exactly the five existing C ABI functions, verified by `nm`.

Engineering passes: 76,800 integer attack/release bit checks (1–400 ms, six rates), 231,360 fractional attack-index/release-interpolation checks including half-adjacent floats, 275,454 finite/domain checks, 16,932 physical-cache checks, 204 reset checks, 18 bit-exact 1/37/128-frame block/reset comparisons, 36 invalid/out-of-range Speed sanitation cases, and 12 neutral/active onset cases. Onset stays at the procedural input's frame 17 and reported API latency stays zero. All eight actual integer-anchor development streams are bit-exact to baseline. These establish scoped engineering behavior, not waveform identity or hardware roundtrip latency.

Coverage is 44 full + 975 original named + two supplemental prefix aliases = **1,021 scalar records**. Candidate and locally reproduced baseline use the original canonical nominal physical controls; cached public-readback provenance is not silently substituted for controls. The common scorer preserves the separately frozen actual-readback controls for seen holdouts, which were not reached here. Full 248 and its nested means are intentionally unevaluated after the frozen panel veto. No fresh reference loads, native 387/ARM/state/UI promotion validation, listening or device tests were performed for this rejected law. Candidate audio was discarded casewise; no audio arrays were saved.

`RESULT.json` is authoritative; `run/` retains every scalar case and original common-scorer verdict. `ENGINEERING.json`, `BASELINE-IDENTITY.json`, `SCALAR-AGGREGATE-AUDIT.json` and reporting-only `REPORTING-AUDIT.json` retain the checks. The patch is research-only. Any future integration must preserve root's newer main `a8805315` QuickMatch fix and apply a minimal accepted change; this epoch header must never replace current main's header or 387-parameter wrapper. No production, Git, Waves, device or other lane changes occurred.
