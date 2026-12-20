# Shared control delivery in Focus DX 1.1.0

This is an unreleased source change. It corrects the MPC wrapper's frequency
handoff when Priority, Frequency, Tilt, shape and other controls change together.
Both formats already used `focus::Dynamics`; they now also use the same owned
control-history model in `include/focus/control_delivery.hpp`. The DSP equations
and existing zero-sample processing latency are unchanged.

The previous music study found eight native-wrapper failures among 944 cases.
The matching experimental VST3 passed all 944. In the failing native cases,
frequency feedback was not delivered on the following audio block. The shared
model preserves the requested current-block frequency and delivers feedback as a
later frequency fact. It handles variable low-frequency history; no fixed 20 Hz
substitution or compensating audio delay is added.

## WAV validation

Ten independent work lanes investigated control history, shared delivery,
ingress, WAV selection, publication, state, host order, ARM operation, regression
parity and acceptance. Work ran in batches, with at most four active agents
including the coordinator.

Twelve new WAV sources were selected from the discovered MPC SD inventory,
excluding the prior study's ten sources. Each selected original was copied
locally and hash-verified before local decoding. The inventory was incomplete;
this is a seeded sample of the discovered pool, not the entire SD card. Excerpts
total 36.29 seconds and retain original rates and amplitudes. No FLAC files were
used in this follow-up.

The frozen run covered 1,592 cases per candidate format:

| Reference scope | Cases | Music numerical passes, each format | Music byte-exact, each format |
| --- | ---: | ---: | ---: |
| Fresh installed IDX Live, new WAVs | 640 | 640 | 521 |
| Fresh installed IDX Live, original eight failures | 8 | 8 | 8 |
| Accepted-output replay, previously IDX-exact music | 944 | 944 | 944 |

The 640 new cases include 360 grid settings, 240 common anchors, 24 automation
cases and 16 low-frequency-history cases. These exercise Priority frequency,
gain, shape and Tilt, including combined dynamics/Mix automation and 37/54 Hz
history at 128/512-frame blocks.

All eight original failures became byte-exact over the music frames in fresh
direct comparisons. Their previous worst relative RMS error was approximately
25.23%, with worst peak error 0.201009 FS. Across all 648 fresh comparisons, the
119 non-byte-exact music results differ only by subnormal floating-point values;
worst peak error is below 1.18e-38 FS. Both formats pass the unchanged gates of
relative RMS error <= 1e-4 and peak error <= 1e-4.

All 1,592 complete native outputs match the matching VST3 outputs byte-for-byte,
including the one-second scored silent tails. Against their respective
references, 956 complete streams are byte-exact: 944 replays and 12 fresh new-WAV
cases. Every full-stream and tail numerical gate passes. Replay tails are
compared with accepted Focus output, not a fresh IDX render.

Scoring uses original sample positions, with no alignment, gain fitting,
normalization, resampling, preroll or omitted clipped samples. All recorded host
latency reports are zero. This is finite numerical evidence, not a universal
equivalence or blind-listening claim. Native audio was hosted on the Mac, not
newly tested on the MPC CPU.

The later native concurrency correction was qualified separately: all 1,592
complete outputs from the final native binary match both frozen format outputs
exactly, including their silent tails. This carries forward the 648 fresh-reference
and 944 replay results above; it adds no new vendor captures. Its concurrent
behavior is covered by the owned forced-interleaving regression, not inferred
from serial music tests.

## Control and state guarantees

The native wrapper publishes one coherent ingress image, retains requested
physical controls, and commits frequency feedback with bounded operations.
Host writes that arrive after the observed feedback predecessor invalidate its
commit. A concurrent
frequency record from a newer control context is deferred until that context can
be consumed; feedback cannot commit against that deferred record. An equal
context may be consumed as a coexisting control cut, then remains subject to the
shared dispatch prefix and its resulting feedback.

The native audio acquisition adds no host calls, SDK setters, locks or retry
loops. The external control path supports one serialized writer. Unsupported
overlapping control actors are rejected. Non-audio save snapshots may retry and
can starve under continuous edits.

Parameter order and all 387 native IDs, UID `FQsg`, four programs, FreqHeads
branding and the ordinary version-2, 8,944-byte state envelope and existing
optional extensions are retained. Project/preset
load recalls controls and existing Priority/Tilt/Mix state, then initializes the
new frequency-delivery history from those controls. Partial state loads that
omit Frequency preserve its committed value; invalid program IDs are no-ops.
This is functional recall, not uninterrupted private-history continuation or
vendor-state compatibility.

## Desktop scope and regression tests

Use `-DFOCUS_EXPERIMENTAL_I100_FEEDBACK=ON` for the matching desktop path, as shown
in [the build guide](BUILD.md). It remains off by default. The legacy off path is
not qualified for the corrected combined-control behavior. The experimental
desktop host/controller bridge still uses format-specific synchronization and
callbacks; the native audio acquisition guarantee does not apply to that bridge.

Public owned-code tests cover current/next-block delivery, shared source
dispatch, publication, stale feedback, canonical recall, partial states,
invalid programs, notification overlap and forced control/audio interleaving.
They require no vendor plugin or reference audio. Actual audio comparisons are
separate acceptance evidence. Arbitrary coalesced sub-ULP raw control histories,
all DAWs, uninterrupted feedback-history restoration and new MPC hardware
performance are not qualified by this study.
