# Diode-style peak detector, lane07

**Rejected.** One globally fixed detector recurrence was tested on exact main `1d4bb919`: `attack=E+(inst-E)*a`, `release=E*(1-r)`, `E=max(attack,release)`, starting at zero. The original absolute analysis-MID input, attack/release coefficients and every other DSP equation remain unchanged. This is distinct from switched A/R and the earlier two-state parallel-maximum detector.

All eight fixed streams completed: **8 full +511 original named windows =519 records**, plus two explicitly requested startup anchors. The remaining216 streams and required193/192,195/194,199/198,224/223 aggregate gates were not evaluated because the panel failed. Every original overlapping, aliased or correlated window was retained; these are not independent observations.

The four manual full-stream mean ABS RMS target passes: **0.0124827656039 → 0.00034101718879**, decrease 0.0121417484151 (required ≥1e-6). This is driven by Soft96; the other three manual full-stream ABS errors rise.

| Fixed stream | Baseline ABS RMS | Candidate ABS RMS | Material records | Unexpected clipping count |
| --- | ---: | ---: | ---: | ---: |
| auto-active-soft-manual-r096000 | 0.0490955439878 | 0.000249376514156 | 33 | 1356→0 |
| auto-active-hard-manual-r048000 | 0.000383572190841 | 0.000445065713617 | 49 | 0→0 |
| auto-active-soft-manual-r048000 | 0.000372442319494 | 0.000432270977288 | 49 | 0→0 |
| auto-active-hard-manual-r096000 | 7.95039173033e-05 | 0.0002373555501 | 49 | 0→0 |
| speed-dev-soft-combined-r96000-q2p0 | 0.667474741408 | 0.0120670014773 | 0 | 101302→0 |
| new-reset08-strong-limiting-mix-output-r96000 | 0.106638280741 | 0.115402071164 | 9 | 1273→1776 |
| guard-cold-soft-r044100 | 0.00105752559031 | 0.00112029776765 | 16 | 0→0 |
| unseen-06-near-unity-fractional-priority-r48000 | 0.000606220849173 | 0.00061995166314 | 4 | 0→0 |

There are **0 strict losses, 209 material regressions, and1 case with an increased unexpected-clipping count**. Case08 increases from1,273 to1,776 channel samples:634 newly clipped locations and131 removed, net+503. The count increase is the rejection gate. q2 improves strongly and loses its unexpected clipping; that does not override the other failures.

The first Soft96 failing window is `step2-first512samples`, stereo `[240000,240512]`: RR0.0151745870→0.0197011851 (increase0.0045265980, allowed0.001). Explicit case08 `[0,480]` and guard44 `[0,882]` anchors do not regress materially, but their full streams and other original windows fail.

Engineering passes:163,840 analytic rise/fall samples (maximum error7.63e-16 against prospective1e-8 absolute bound),655,360 all-band recurrence checks (maximum error0),320 zero-reset band checks,12 block-partition comparisons plus4 reset repeats bit-exact, and8 neutral/active impulses with measured and reported onset/latency0. Relative recurrence roundoff is reported separately; no extra exact-unity gate was imposed.

All eight baseline full/window metrics were recomputed exactly before any candidate output. The final saved-array audit reproduces all519 records, both anchors, and every rejection decision exactly. All1,242 frozen pins verify before and after. Only the private archived dynamics header changed; production tracked source/index and the387-parameter/state8944 contract remain untouched.

No reference-plugin loads/captures, new references, fitting/alignment, retuning, device actions or production changes occurred. All data are previously seen development evidence. This result establishes neither vendor architecture nor audible identity; no promotion is proposed.

Local evidence: `FREEZE.json`, `SCALAR-SUMMARY.json`, `RUN.json`, `ENGINEERING.json`, `FINAL-REVIEW.json`, `SOURCE-MANIFEST.json`, `candidate.patch`, and `OUTPUT-PINS.json`. Dense arrays, archive, test executables and libraries remain private.
