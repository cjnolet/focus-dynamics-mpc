# Validation

The next build aligns gain controls and meter scales at -60..+12 dB. Its new
endpoints, 0 dB defaults and legacy-state migration have separate native and
desktop checks. Historical reference comparisons below retain their original
control ranges and are not a requalification of the new normalized gain mapping.
See [gain/meter range checks](validation/gain-meter-range.json) for that scope.

The tested Focus DX 1.1.0 implementation fixes eight native combined-control
failures and preserves matching native and experimental desktop output across
the music cases below. This is finite numerical evidence for specified builds
and control sequences. It does not establish universal identity or a listening
test result.

Version 1.1.0 was a development milestone. Release 1.2.0 retains that engine
with the subsequent CPU and UI corrections; its MPC downloads select the
bounded-approximation profile in [Performance](PERFORMANCE.md). These music
comparisons host the native MPC library on a Mac. The owner accepted the latest
UI preview on MPC XL / OS 3.11.0.12, but an exact 1.2.0 release hardware test is
not recorded. The 1.0.0 hardware record remains tied to that older release.

## Music results

The qualification separates new reference renders from replays of previously
accepted Focus output. Each case includes its music frames and a one-second
silent tail.

| Cases | Comparison target | Count | Music byte-exact | Complete stream byte-exact |
|---|---|---:|---:|---:|
| New WAV excerpts | Fresh installed IDX Live | 640 | 521 | 12 |
| Original failing profiles | Fresh installed IDX Live | 8 | 8 | 0 |
| Previous music cases | Accepted Focus output hashes | 944 | 944 | 944 |
| **Total** | **648 fresh comparisons + 944 replays** | **1,592** | **1,473** | **956** |

Among the **648 fresh comparisons, 529 music outputs are byte-exact**. The other
119 differ only by subnormal floating-point values, with maximum music peak
error `1.1754921087447446e-38` FS. Every music, MID, SIDE, tail and complete-stream
comparison passes both unchanged numerical gates:

- Relative RMS error <= `1e-4`.
- Peak sample error <= `1e-4` FS.

Music and complete-stream exactness are different results. The eight repaired
profiles are byte-exact over their music frames, while their tails retain tiny
subnormal differences. Across complete streams, maximum peak error against the
respective comparison targets is `1.1754940705625946e-38` FS. Replay tails are
compared with accepted Focus output, rather than a new IDX render. No values
were flushed to zero before scoring.

## Final native and desktop artifacts

After the control, concurrency and branding changes, the final native and
desktop binaries were checked against both frozen format outputs from the
qualification above.

| Final format | Complete output hashes reproduced | Channel samples compared |
|---|---:|---:|
| Native MPC library, hosted on Mac | 1,592 / 1,592 | 904,376,668 |
| Experimental desktop VST3 | 1,592 / 1,592 | 904,376,668 |

All hashes match, including the one-second tails. These are artifact regression
checks using the same cases; they add no fresh reference captures. Native and
matching desktop output remain byte-identical to one another across this set.
Binary identities and counts appear in the [validation summary](validation/summary.json).

## What changed

The preceding 944-case study found 936 native music passes and eight failures;
experimental desktop music matched the reference in all 944 cases. Independent
worst native errors were approximately **25.23% relative RMS** and **0.201009 FS
peak error**. The failures involved combined Priority, Frequency, Tilt, shape and
dynamics/Mix automation.

Both formats already used `focus::Dynamics`. The DSP equations are unchanged.
The correction also shares the owned control-history model. It preserves requested Frequency for the current
block and delivers resulting feedback as a later Frequency fact. Variable
low-frequency histories, including 37 and 54 Hz, are exercised. No fixed 20 Hz
substitution or compensating signal delay is added.

## Inputs and comparison protocol

The two studies use **22 locally copied WAV sources at 44.1 kHz**, totaling about
**74.24 seconds of unique short excerpts**. Twelve sources are new and disjoint
from the original ten. The discovered MPC SD inventory was incomplete, and no
actual FLAC source was tested. Selection was seeded within the readable,
discovered pool, with balanced setting assignments rather than every possible
file-by-setting combination. This is not a representative census of music or a
full-length mix benchmark.

Original files were copied and hash-verified locally before decoding or
rendering. Rates, amplitudes, physical requests, setter order, event sample
positions and callback partitions are preserved. Scoring uses unshifted output:
no alignment, gain fitting, normalization, resampling or preroll. Clipped samples
remain included. All recorded host latency reports are zero; reference latency
is not modeled as intentional signal delay.

RMS metrics use float64 energy sums without a denominator floor. Zero reference
energy and zero error produce zero relative error; nonzero error against zero
reference energy is undefined and fails the strict gate. Byte-exact checks use
the actual float32 sample representation. The full-stream hashes include every
frame in interleaved left/right order.

## Concurrency and saved state

A separate forced-interleaving test exposed a native concurrency error: an old
control image could consume a future Host Frequency record and overwrite that
request with stale feedback. The corrected path defers records from newer
control contexts at both consumption and feedback commit. Equal-context
coexisting cuts remain supported. The deterministic regression passes normally
and under ASan/UBSan and TSan; removing the guard reproduces the failure. Serial
music results alone are not used as concurrency proof.

Native identity remains UID `FQsg`, 387 ordered parameter IDs and four programs.
The ordinary native state remains version 2 and 8,944 bytes, with its existing
optional extensions. Cross-build tests pass **80 restores in 40 directional
scenarios**. Fifteen compatibility control fields (including cleared momentary Quick Match) and complete Output/H007 extensions
retain their exact values; 372 monitor fields are explicitly outside persistent
state equality.

Desktop qualification includes **3,184 read-only state saves** without public
control changes. Final states comprise 1,528 canonical `FocusDynamics` roots and
64 legitimate `FocusDynamicsHistoryV1` roots carrying control history. An older
observer initially rejected that existing versioned format after 759 completed
exact cases. Its failed attempt and raw reproduction were retained; a separately
frozen strict decoder then completed all 1,592 cases. Production state and audio
gates were unchanged.

Loading a project restores visible controls and serialized Priority/Tilt/Mix
targets, then initializes the new private Frequency history from those controls.
This is canonical recall, not uninterrupted hidden-history continuation or
compatibility with another product's state.

## Scope and reproducibility

The matching desktop build requires
`-DFOCUS_EXPERIMENTAL_I100_FEEDBACK=ON`; the option remains OFF by default. The
legacy OFF path is not qualified for the corrected combined-control behavior.
The desktop bridge still uses format-specific synchronization and host
callbacks, so it does not inherit the native audio-acquisition guarantee.

Native control acquisition adds no locks, host calls, SDK setters or retry loops
under one audio actor and one serialized control writer. Unsupported overlapping
control actors are rejected; non-audio saving may retry or starve. Arbitrary
coalesced tiny raw writes can differ between host delivery
models. All DAWs, sample rates, control histories, listening outcomes and new MPC
CPU/performance behavior remain outside this music study's qualification.

Original local inputs, plans, readbacks, output hashes, raw state evidence,
failed attempts and binary identities are retained privately. Public tests use
short generated signals and casewise cleanup; reference audio and private music
are not distributed. Historical measurement levels and experiment records are
available at [archive commit 22ea3168](https://github.com/freqheads/focus-dx-mpc/tree/22ea31684326a17910a62c37c7a0381eb8400e55/docs).
Older Standard-IDX latency models and 0.x results retain their historical scope.
