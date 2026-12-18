# Five sustained-unity state policies

For a fixed second-order section, let e[n]=y[n]-x[n]. Subtracting the input from the original DF1 recurrence gives

e[n] = c0*x[n]+c1*x[n-1]+c2*x[n-2]-a1*e[n-1]-a2*e[n-2].

With z=zero, p=z*ratio and D=1+p*k+p*p, define d=z-p and s=z+p. Then c0=(d*k+d*s)/D, c1=2*d*s/D and c2=(-d*k+d*s)/D. This is exact-arithmetic fixed-transfer equivalence to main, using cancellation-free coefficient differences already derived in C07. Each new model retains the same frozen poles, root, filter grid, envelope and master controls. Fixed-coefficient unity starts with zero residual, so all policies give the exact identity transfer. Floating transfer error has the prospectively declared physical tolerance; no extra exact-internal-unity test is imposed.

Main forces y=x at every unity sample while shifting actual x/y histories. In residual coordinates, one such sample changes (e1,e2) to (0,old_e1). Two CONSECUTIVE wired samples therefore erase both residual components, independent of input. C16 instead emits wire at unity while advancing the natural hidden residual; it never erases that state.

E016 retains C16's external wire and natural hidden advance on a first isolated LUT-unity sample. From the second consecutive processed unity sample, both residual slots are zeroed. This reproduces main's complete residual erasure after two wire samples while avoiding main's isolated one-component reset. E017 uses two consecutive true adjacent-float-gain equalities instead. A false equality breaks that streak, even if the rounded LUT ratio is one. The core passes this authoritative flag at each edge; preparation/setPoleRatio never advances a counter.

E018 allows the natural x+e output on the first unity sample, then wires and clears both from the second. E019 emits wire on the first unity sample but freezes its two hidden residual values; the second clears both. E020 immediately clears both only for true adjacent-gain equality, while accidental rounded unity emits wire and advances natural hidden state. The old true-equality full-clear model in parallel20/02 emitted x+e on accidental unity; E020 therefore differs in its externally visible unity behavior as well as using factored coefficient arithmetic.

Counters belong to each channel, saturate at two, reset on the relevant nonneutral sample and are reset with all filter histories. No audio sample is buffered or delayed. No process/click allocation is introduced. The two-sample criterion is the existing second-order memory length, not a fitted timeout or an adjustable parameter.

These policies do not prove global time-varying stability. Erasing state after a run bounds that local stored residual at that point, but isolated unity transitions and nonunity coefficient motion may still amplify. The full declared switching grid must be measured and failures retained. Source eligibility additionally requires all waveform, clipping, strict, mean and latency gates. All data are seen development, not fresh acceptance or an audibility result.
