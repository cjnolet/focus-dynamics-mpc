# Canonical-Q hybrid realizations, E036–E040

The three canonical Butterworth sections have index 0 Q=.5176380902050415, index 1 Q=.7071067811865475, and index 2 Q=1.9318516525781366. Selection uses these fixed indices in every one of the fifteen crossover edges. It never depends on current Q comparisons, band, sample, controls, case or output.

Each component has the same frozen transfer function

`H(z) = [(1+zk+z²) + 2(z²−1)z^-1 + (1−zk+z²)z^-2] / [(1+pk+p²) + 2(p²−1)z^-1 + (1−pk+p²)z^-2]`,

where `z=πfc/fs`, `p=z*ratio`, and `k=1/Q`. The variable named z in this formula is the analog normalized frequency, while z^-1 denotes a unit sample delay in the polynomial notation.

Original DF1 stores actual previous input/output. E016 stores the residual `e=y−x`, emits wire at exact ratio=1 and clears both residual histories after two consecutive processed unity samples; its expanded numerator is exactly N−D. The physical Cayley state uses bandpass/lowpass coordinates, with output `x+k(h−1)v1+(h²−1)v2`, `h=1/ratio`; eliminating those states gives the same numerator and denominator. There is no added FIFO, sample delay, global gain or change to the coefficient/controller laws. Equal fixed transfer does not imply equal time-varying state transport.

E036 uses E016 for index2 only; E037 index0 only; E038 index1 only. E039 uses physical Cayley for index2 only; E040 indices0 and1 only. All other sections remain original DF1. These hybrids were not the prior all-section E016/C04 trials or the prior reversed-SOS order experiment. Their falsifiable question is whether the resonant-mode subset responsible for the burst can be changed while retaining the cold witness and other original matches.

Static testing separately exercises every canonical index and the complete shelf. Domain testing confirms the selected component is actually used. Synthetic switching includes 144 section rows plus 48 full-shelf rows, each with 262144 samples, repeated under ASan/UBSan. Any original/hybrid LTV divergence remains a rejection even if the waveform means improve. The five models are frozen together before these tests run.
