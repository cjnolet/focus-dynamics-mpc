# Canonical-Q hybrid experiments E036–E040

All five fixed global hybrids are rejected. No production or hardware changes were made.

| ID | Changed canonical sections | q2 RR | q2 unexpected clips | Cold first480 RR | Material records incl. aliases |
|---|---|---:|---:|---:|---:|
| E036 | Sustained-unity residual only in highest-Q section | 0.22060127 | 0 | 0.040269112 | 7 |
| E037 | Sustained-unity residual only in lowest-Q section | 12.143353 | 101299 | 0.03823453 | 10 |
| E038 | Sustained-unity residual only in middle-Q section | 12.143378 | 101301 | 0.038620619 | 11 |
| E039 | Physical Cayley only in highest-Q section | 0.22481118 | 0 | 0.047547538 | 10 |
| E040 | Physical Cayley only in lowest and middle-Q sections | 12.13933 | 101246 | 0.052327875 | 17 |

Main q2 RR is12.14333549 with101302 unexpected clipped channel samples; cold first480 RR is.03680020008. Highest-Q-only E016 (E036) removes q2 clipping and lowers RR98.1834%, but cold first480 RR rises to.04026911, one clipped sample is added there, and four other active-soft96k named records regress materially. Highest-Q physical (E039) similarly removes q2 clipping but worsens the cold prefix further. Low/middle-only replacements retain the large q2 defect.

All40 full streams/2555 named records, ten supplemental prefix aliases and ten no-QuickMatch candidate streams completed. No baseline strict records were lost. E036/E039 reduce stationary26 wet future/recent power47.15184→approximately1.273; all-section E016 had reached1.00510, so partial replacement leaves more of that error. Static/domain pass normal+ASan/UBSan; all192 switching rows/model are finite. The frozen independent-bitexact scalar check retains4E039 and9E040 normal failures (max5.55e-16 and3.41e-13); these gates were not relaxed. All blocks are37/128exact, API latency is0, and all measured candidate onsets equal main.

This isolates the highest-Q mode as the main contributor to the largest burst in these tests while showing that its isolated replacement cannot meet the complete waveform gates. It does not establish vendor architecture, arbitrary LTV stability, audibility or identity. All data is seen development evidence. No candidate qualified for D01/D06/full224 extension. Nested full224 means, fresh references and actual387native/ARM acceptance remain unevaluated.
