# W092 — nearest-public attack plus fixed internal time offset

**REJECT_NO_FEASIBLE_TRAINING_TRIAL**. One registered calibration tested all 17 global offsets from 0 to 2 ms at 0.125 ms intervals, plus unchanged E056. The 26 Speed streams, default19 and three fast rate analogues form 46 unique training streams. Every arm completed the same original full/named records; outputs were discarded casewise.

The attack time is `(qPublicSpeed + delta)*.001*timeFactor`. The public quantization is exactly W089, including binary32 normalized reconstruction. Offset zero retains the exact W089 attackTable path. Positive offsets evaluate the exponential only when physical Speed changes. Release interpolation, p.speed/readback/cache and all other model/state paths remain unchanged. This is an envelope ODE constant, with no fitted signal lag or audio FIFO.

Both primary groups independently require at least 1% lower mean ABS and RR with nonincreasing peak versus E056. Every strict/material/clipping gate, full-training/default means and every nonempty root-group intersection mean are hard constraints. Selection minimizes equally weighted, baseline-normalized Speed26 and fast3 mean ABS among feasible trials; no fallback is permitted.

| Offset ms | Objective | Speed target | Fast target | Strict losses | Material records | Clip increases | Feasible |
| ---: | ---: | :---: | :---: | ---: | ---: | ---: | :---: |
| E056 control | 1.0000000000 | False | False | 0 | 0 | 0 | False |
| 0.0 | 1.0042532685 | False | False | 0 | 74 | 0 | False |
| 0.125 | 0.9865956851 | True | True | 0 | 74 | 6 | False |
| 0.25 | 0.9701201815 | True | True | 0 | 20 | 6 | False |
| 0.375 | 0.9546081204 | True | True | 0 | 18 | 6 | False |
| 0.5 | 0.9402425719 | True | True | 0 | 30 | 8 | False |
| 0.625 | 0.9269016686 | True | True | 0 | 35 | 8 | False |
| 0.75 | 0.9141830758 | True | True | 0 | 37 | 8 | False |
| 0.875 | 0.9025555649 | True | True | 0 | 47 | 8 | False |
| 1.0 | 0.8916697748 | True | True | 0 | 57 | 8 | False |
| 1.125 | 0.8818420347 | True | True | 0 | 65 | 8 | False |
| 1.25 | 0.8723922796 | True | True | 0 | 80 | 8 | False |
| 1.375 | 0.8638483010 | True | True | 0 | 99 | 8 | False |
| 1.5 | 0.8559908904 | True | True | 0 | 117 | 8 | False |
| 1.625 | 0.8489109048 | True | True | 0 | 146 | 8 | False |
| 1.75 | 0.8424532753 | True | True | 0 | 171 | 8 | False |
| 1.875 | 0.8365623859 | True | True | 0 | 178 | 8 | False |
| 2.0 | 0.8313369552 | True | True | 0 | 194 | 8 | False |

Selection: **NO_FEASIBLE_TRIAL**. No remaining202/reserved cases or full248 replay was run.

Coverage per arm: 46 full + 977 original named + 2 supplemental prefix aliases = 1025 scalar records. The 18 arms are one calibration experiment, not 18 workers. Every positive-delta scalar record remains in its trial folder.

Engineering passes for all18 arms: exact coefficient/release expressions, finite domain/cache/reset, Decimal80 sparse coefficients, bounded analytic recurrence, block partition equality, exact neutral/bypass behavior, first signal at procedural input frame17 and reported API latency0. Causal analysis/filter phase is separate from API/onset latency. All libraries hide C++ and export exactly the five intended C ABI symbols.

Own unchanged E056 reproduces all46 accepted cached arrays uint32-exactly and all scalar metadata. Offset zero is source-identical to W089, reproduces all44 saved W089 raw hashes/scalars and both extra fast cases against its original library; all actual-integer control streams also reproduce E056. The scalar mean audit uses independent math.fsum over saved scalars; it is a same-worker audit, not a second waveform capture.

No fresh reference loads, production/Git/wrapper/device actions, retained candidate audio, per-case tuning/alignment or promotion occurred. No native387/ARM/state/UI, hardware CPU or listening validation was needed for this failed training model. Main5315 QuickMatch and the387-parameter wrapper must remain intact in any future integration; these epoch headers are research-only. Exact private trial patches, all failures and pins remain beside RESULT.json.

Reporting precision: the1,530 Decimal80 coefficient checks cover the17 quantized-offset arms; unchanged E056 uses exact original-expression C++ checks. Clipping increases in the table are entries for two retained conventions, representing three or four unique physical cases. No top-level candidate patch was selected; every exact trial patch remains under `trials/D00..D16/candidate.patch`. The separate saved-scalar/source audit reproduces every guard, reference flag and no-feasible selection without new waveform rendering.
