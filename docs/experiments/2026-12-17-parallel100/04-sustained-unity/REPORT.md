# Five sustained-unity state experiments, E016–E020

All five fixed experiments are complete and rejected. Each is a distinct state policy frozen before model outputs. No parameter case or individual engineering assertion is counted as an extra experiment. Main baseline is f0ac24a314236fbfe69d992ad6544436c0d41a47; all 224 unused-button baseline streams are bit exact to normative b95 and all 4483 baseline scalar records were rechecked before candidates.

| ID | Full / original named | Nonfinite cycles / total | Strict losses | Original material + supplemental | Clip-count cases | Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| E016 | 224 / 4259 | 0 / 144 | 0 | 2 + 1 alias | 1 | Rejected |
| E017 | 8 / 511 | 11 / 288 | 0 | 2 + 1 alias | 1 | Rejected |
| E018 | 8 / 511 | 0 / 144 | 0 | 2 + 1 alias | 1 | Rejected |
| E019 | 8 / 511 | 5 / 144 | 0 | 2 + 1 alias | 1 | Rejected |
| E020 | 8 / 511 | 11 / 288 | 0 | 2 + 1 alias | 1 | Rejected |

E016 makes useful engineering progress over unaccepted C16: clearing BOTH residual components after two consecutive processed LUT-unity samples removes all 11 prior nonfinite cases in the same 144-row switching grid. E018 also has no nonfinite switching row. E016 preserves all baseline strict records across all 224 full/4259 named records and improves all nested primary mean gates. Its all 224 RR is .566956909215→.103010471479 and ABS.0226164956791→.00845121521054. This is measured residual reduction, not audible similarity or a global stability proof.

The remaining sonic blocker is unchanged: the case08 first 480 stereo interval has two original material aliases plus one supplemental duplicate. All five models worsen that same interval and increase full-case unexpected clipping COUNT 1273→1274. E016 first 480 RR is .0368002000750→.0436329284928; peak .273612357676→.303013063967. This prevents source promotion. E017/E019/E020 additionally retain11/5/11 nonfinite cycle rows respectively. The latter counts include both true/false unity-authority flags for E017/E020; they are288-row grids, not144.

All five remove the q2 burst/clipping witness and the fixed case26 no-Quick Match wet-power burst. E016 q2 ABS.667474741408→.0121256050735 with 101302→0 unexpected clips; case26 future/recent wet power 47.1518432→1.00510497. No repeated-click workflow or actual IDX button algorithm is retested. The no-QM comparison uses both original 11 s cases 26/27, full observer/plain parity and all 110 bins, not selected event samples alone.

The five policies are documented in DERIVATION.md. E016 uses natural hidden state until a second consecutive LUT-unity sample clears both residual slots. E017 requires consecutive true adjacent-gain equality. E018 emits a natural first-unity sample; E019 freezes hidden residual on that first sample; both clear from the second LUT-unity sample. E020 immediately clears both only on true equality, while still externally wiring accidental LUT unity. E020 therefore differs from the prior true-equality full-clear proposal, which emitted the natural tail on accidental unity. Counters advance per processed sample/channel, not during prepare or coefficient updates.

Original setup/fixture failures remain. A pre-freeze Python metadata token else144 caused a SyntaxError; original freeze.py and its hash are preserved, while freeze_v2.py changes whitespace plus provenance pins only. E017/E020's original exact fixture fails 8/288 comparisons because simplifying away zero feedforward terms changes compiler FMA contraction by at most 1.11e-16. An additive frozen full-expression oracle keeps the exact gate and passes all 288 checks normally/sanitized. Original files, failed preflight, errors and frozen plan remain unchanged; original static/domain/cycle outputs are reused, and only corrected oracles and previously unexecuted panels run. Their genuine sonic/cycle failures still reject both candidates.

Independent read-only audits verify 256 candidate arrays, 13138 baseline/candidate metric records, 1024 clipping comparisons, 4096 stored onset comparisons, 2200 observer input-power bins and 110 source paths per model. All 923 frozen provenance checks match, including the original failed fixture and correction artifacts. All defined input-relative onsets and API latencies remain 0. No audio FIFO, delay/alignment fit or omitted clipped samples is added. Source-only format contracts remain unchanged; no actual native/ARM/UI/state build, device/CPU measurement, install, restart or listening/ABX is claimed.

Root owns any later acceptance or integration. These are seen-development experiments; no production source/index, installed plugin, Waves process, device or remote is modified. Raw arrays, binaries, source archives and observer buffers remain local/private. Reports, scalar evidence, patches and pins provide the review trail.

Experiment index (`EXPERIMENTS.json`; see evidence policy) · E016 (`E016/REPORT.md`; see evidence policy) · E017 (`E017/REPORT.md`; see evidence policy) · E018 (`E018/REPORT.md`; see evidence policy) · E019 (`E019/REPORT.md`; see evidence policy) · E020 (`E020/REPORT.md`; see evidence policy) · array audit (`SAVED-ARRAY-AUDIT.json`; see evidence policy) · source audit (`SOURCE-PARITY-AUDIT.json`; see evidence policy)
