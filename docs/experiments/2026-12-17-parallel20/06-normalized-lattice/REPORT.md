# Normalized lattice / ladder engineering — original frozen run

**Rejected at the frozen static gate. No sonic stream was rendered in this run.**

The exact current-main second-order shelf was expressed as one normalized Schur lattice with a direct/ladder output. The exact-arithmetic numerator and denominator match DF1. The state transition uses two orthogonal scattering operations; with zero input its squared state norm cannot increase under arbitrary coefficient updates. States start at zero and persist at unity; there is no state clearing, state transport, forced-wire branch, gain-law change or audio FIFO.

The frozen grid contains 480 fixed-transfer output comparisons at 44.1/48/96/192 kHz, crossover 60/1000/16000 Hz, pole ratios 0.1/0.5/1/2/10, each of the three Q values and their cascaded shelf, with two deterministic stereo inputs. These are finite output tests at the explicitly frozen input amplitude, not a uniform H-infinity accuracy guarantee.

- All **360 second-order section** checks pass; maximum absolute error is `2.4889476330641758e-12`.
- **119/120 cascaded-shelf** checks pass. At 96 kHz, 60 Hz, ratio 0.1, xorshift input, the maximum error is **`1.4617886012757708e-8`**, exceeding the fixed **`1e-8`** bound. Candidate peak is `7.383720722212801`. The tolerance and failure remain unchanged.
- All 480 comparisons are finite, repeat bit-exactly after reset and preserve causal signal onset. Unity output roundoff is zero.
- All **144 frozen coefficient-cycle** trials pass normalized state-energy bounds: maximum energy `0.9996808869602466`; maximum zero-input energy increment `5e-324`. Both lattice and DF1 remain finite in all 144 trials. Their maximum observed peaks are approximately `15.7338366749`; these cycles do not demonstrate a DF1 instability or sonic advantage.

The original 479/480 static outcome is a rejection, even though its excess is small. No alternative realization, coefficient adjustment, tolerance change, gain fit, alignment, reference load or production edit occurred. The prospective private fullbank library was compiled but not exercised. q2, case08, guard44, common sonic gates and all nested full-suite means remain **unevaluated** here. Baseline sonic scalar recomputation was not reached because there was no candidate sonic scoring.

Source is exact main `14090be`; only `include/focus/live_shelf.hpp` differs in the private archive. Current dynamics, old 0.5.0 endpoints, controls, wrapper387 IDs, four programs, FQsg UID, statev2/8944, FreqHeads, version and zero-latency contract are unchanged by source inspection. Wrapper runtime compatibility was not tested. Historical DF2/DF2T/TPT and normalized-numerator/gain-placement failures remain failures. Reusing their static test grid is explicitly a comparability choice, not a new acceptance dataset.

`FREEZE.json` pins the prospective equations, source, library, grid, data, order and gates. `ENGINEERING.json` retains every static/cycle scalar row; `SUMMARY.json` records coverage and failure. `candidate.patch` is the only DSP source change. Final original-run pins are in `FINAL-OUTPUT-PINS.json`. This result does not identify vendor architecture, establish sonic identity, or qualify for promotion.
