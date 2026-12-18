# W036: independent recent-A/B native acceptance

**Recommend scoped acceptance of exact W031's 65-node Quick Match DSP with exact W024's latest-state notification wrapper, pending root's final decision.** All prospective recent-window, regression and integration gates pass. This is acceptance for setting Output to match recent input/output A/B level. General W031 future-window eligibility remains **false**. Neither the original five future misses nor the three new future misses is waived. No full sonic, audible, installed IDX-button, hardware UI or MPC CPU claim follows.

PLAN-FREEZE.json SHA256 `2f86a838162f30fed057ac48ee4b8da75eb7568d415d93c22c8b29cf13d44e60` was frozen before all W036 scientific outputs. All eight W031 DSP headers are exact; the W024 wrapper is exact apart from W029's single friend declaration. No algorithm, parameter, model, window or branch was tuned, and no production file was edited. INTEGRATION-COMPONENTS.json pins the exact source. The optional friend only stops/joins the worker before owned SDK factory setup and drains after real process publications.

## New prospective panel

The 32 new fixed cases are four rates (44.1/48/88.2/96 kHz) × Mix 17/81 × two new seeded signal classes × Auto Gain off/on. Hard/Soft, Speed 2.7/13/47/125 ms, Priority, shape, frequency, enable, Tilt, initial Output and modest Input trim ±2 dB are balanced/fixed in the frozen case metadata. Signals are seeded colored Gaussian and bounded multitone with periodic short bursts. Raw input RMS ranges 0.099109–0.220320, below the 0.75 bound in every case. Each case is generated in memory and discarded; there is no audio file or output corpus.

Before **any** native click run, fresh exact cores process both legal constant Output endpoints −30/+24 dB through the original reset state and actual SDK-exposed controls. Independent raw-float meters record the input/output 300 ms EMA at 5/7/9 seconds. Every first/third target is independently bracketed. No gain search, root fitting or per-case adjustment occurs.

For the native button, the trigger is requested on the final 128-frame block **ending** at 5/7/9 seconds. Thus the actual processing/command-consumption boundary is exactly the independently bracketed prefix boundary. This prospective convention differs from W024's request-at-boundary/consume-after-128 convention; no old output or old failure is relabeled. Future windows remain the original [6,7), [8,9), [10,11).

For each actual selected float Output, a fresh exact core replays that Output constantly from frame zero to the corresponding consumed-click boundary, without Quick Match calls. Input includes the full actual ±2 dB trim trajectory, its SDK normalized roundtrip and unchanged 20 ms smoother starting at unity. An independent binary64 meter measures raw float post-trim input and output: `P += (1-exp(-1/(rate*.300)))*(power-P)`. This is a past EMA, not a rectangular last-300-ms average. There is no extra priming/reset, alignment, resampling, gain fit, clipped-sample omission, audio FIFO or host-delay copy.

All **64/64** reachable first/third checks pass ±0.1 dB; in fact all **96/96** selected commands pass. Maximum absolute error is **0.006757846815 dB**. The actual SDK/native wrapper and exact core compare **48,628,800 channel samples bit-exactly**, including the independently reproduced input trim. All 96 actual Output targets, only-Output changes, explicit button resets and deferred callbacks pass. All four rates preserve API latency zero, 387 ordered IDs, 15 persistent controls, four program names, FQsg/FreqHeads/version505 and state v2/8944 bytes.

## Future windows remain separate

All new future-window sums, clipping thresholds, peaks and exact future-minus-recent power decompositions are retained. Of 96 checks, 93 pass and the following three first/third checks fail:

| Case | Click | Future output−input dB | Clipped channel samples ≥.989999 |
| --- | ---: | ---: | ---: |
| recent-04-r44100-m81-s0-a0 | 1 | +0.106058963 | 39 |
| recent-23-r88200-m81-s1-a1 | 3 | -0.123595310 | 0 |
| recent-30-r96000-m81-s1-a0 | 3 | -0.123579813 | 0 |

The same recent targets pass. These later-content failures are not calibration targets and do not change the prospective recent gate. New first/second/third clipping totals are 410/401/392. Every clipped sample remains in its metric; ≥.99 legacy counts are retained separately.

## Prior coverage independently reduced

Pinned W031 scalar data are independently reduced, without new reference calls, captures or old audio rerenders: all 16 DC boundary cases and eight strong-clipping cases retain every recent first/third pass. Their original five strong future misses remain, including four first/third misses. All 192 prior future records (64 cases × three clicks) retain BOTH 33-node and 65-node errors, their difference, both clipping thresholds/counts and count differences. The 32 quiet original programs retain all 64 candidate first/third passes; none of the 32 E056 baseline passes is lost. The earlier W031 unused-button 248 exact-output and normal/sanitized oracle/analytic evidence is reused as pinned component evidence, not claimed as a new run.

The independent standard-library audit performs **1502** scalar/source/pin checks with no DSP/helper import, audio decoding or rendering. It verifies endpoint input identity, raw-meter dB math, future/recent identities, causality boundaries, all original failures and exact component scope. Additional dependency pins were sealed before their scalar reduction; original frozen plan and scientific code remain unchanged.

## Combined native engineering

Fresh combined-source SDK native, ARM32 and ARM64 builds pass validation with **zero SDK errors/warnings**. Exact W029's 32 deterministic real-SDK ownership cases pass normally and under ASan+UBSan with empty sanitizer stderr: latest later host/state Output B wins, a newer pinned trigger survives the old reset, sticky coalescing and guard behavior hold. The tests never inject pending flags. Leak checking is disabled as unsupported. Prior W024's larger TSan/concurrent/lifecycle evidence is reused for the unchanged wrapper; combined DSP TSan and MPC execution were not rerun here.

The unchanged W024 native helper freshly runs **75 cases/225 clicks**, comparing **103,608,300 channel samples** against the exact combined core with zero errors/mismatches. All 225 Output mappings, only-Output/trigger changes, guards, 225 exact-zero reset callbacks and 48 changed-Output callbacks pass. Saved-control recall, state-load/reset audio, resume/reset audio and API/neutral onset zero pass. An independent **733-check** review verifies 24 fixed/out-of-place versus irregular/in-place full-hash and target pairs, the metadata, and no quiet E056 first/third pass loss: original native baseline 60/96, candidate 96/96. All native75 future/clipping differences remain descriptive records; they do not erase the strong/new-panel future rejection.

One retained new-harness compiler warning identifies a pointer comparison in its direct vendor assertion. The separate unchanged native75 host verifies actual SDK vendor text by string value, and exact wrapper/source pins establish unchanged FreqHeads identity. No harness source was edited after outputs and no audio was rerendered to change this reporting limitation. SDK validation itself has zero warnings.

The existing W031 five-trial local Mac cost ratio is **1.39143519015× E056**, about 39.1% more time, with 2,080 bytes in four 65-double arrays. This is pinned prior source evidence, not a new benchmark or an MPC CPU certification.

Total fresh W036 audio parity coverage is **152,237,100 compared channel samples**, 107 native programs and 321 selected-command comparisons. This combines the new32 and the original75 runtime suites, not 107 independent unseen research cases. The 16DC/8strong/40quiet data are explicitly reused. Only scalar JSON, sources, private binaries/build products, patches and hashes remain; owned compiler caches are removed after all writers close. No Waves/plugin reference load, source/Git/index action, hardware operation, deployment, install or restart occurred. Root owns final scoped acceptance and any later publication/device approval.
