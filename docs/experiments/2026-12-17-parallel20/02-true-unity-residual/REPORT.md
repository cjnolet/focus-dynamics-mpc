# True-equality residual DF1: rejected

The fixed candidate failed the case08 startup guard. Coverage stopped at **2 full streams +27 named windows (29 records)** after the predeclared necessary veto. The remaining eight necessary witnesses and all full-suite means are untested.

The baseline is exact main `14090be2b0d0f14ff5ecdd95071d424c13d2b05a`. The private archive changes only `include/focus/dynamics.hpp` and `include/focus/live_shelf.hpp`; all 276 other tracked files are unchanged, including the MPC387 wrapper, UID FQsg, four programs, statev2/8944, FreqHeads and version.

The hypothesis stores residual `u=y-x` in the algebraically derived DF1 recurrence:

`u=(b0-1)x+(b1-a1)x1+(b2-a2)x2-a1*u1-a2*u2; y=x+u`.

Both residual slots clear only when the adjacent float band gains compare exactly equal. Unequal gains whose LUT root rounds to one continue the recurrence. Coefficients, LUT, shelf geometry, detector, curve, drive, Knee, scaling, master, Mix and audio latency retain their baseline definitions. Substituting `y1=x1+u1` and `y2=x2+u2` into DF1 gives this recurrence directly; no compensation was fitted.

This is an explicit current-main adaptation of prior residual work. Historical pure NoID lost near-neutral strict passes. Historical exact-unity residual retained the previous residual in its second slot and failed a Priority-shape stream. The present candidate clears both slots at true equality, so it is source-distinct. Those historical failures remain rejected; complete LUT-unity history clearing also previously failed startup.

Before any sonic output, [the freeze](EXPERIMENT-FREEZE.json) pinned source/library/data, equations, targets, order and gates. All480 fixed-coefficient section/cascade checks passed: maximum difference `1.70080838302e-10` versus the prospective `1e-8` bound; unity roundoff `0.0`. Reset repeats were bitexact and causal onset matched in all480 checks. The test covers44.1/48/96/192kHz,60/1000/16000Hz, five pole ratios, impulse and deterministic noise. Static agreement alone does not predict time-varying behavior.

All **4,483** current-main baseline scalar records were recomputed exactly before candidate scoring. Each rendered candidate stream first reproduced its normative b95 baseline array bitexact through the same raw128/event-boundary protocol.

| Witness | Baseline | Candidate | Outcome |
| --- | ---: | ---: | --- |
| q2 full absolute RMS | 0.667474741408 | 0.0121256048514 | 98.1834% lower;90% target passes |
| q2 full relative RMS | 12.1433354926 | 0.220600539055 | Improves |
| q2 unexpected clipping | 101302 | 0 | Target passes |
| case08 first480 relative RMS | 0.036800200075 | 0.043632933513 | Material regression |
| case08 first480 peak error | 0.273612357676 | 0.303013131022 | Material regression |
| case08 unexpected clipping | 1273 | 1274 | Count increases by1 |

Case08's first480 RR increases by `0.00683273343793` and peak by `0.0294007733464`. The original onset and cold aliases of this same physical window are both retained: **2 material records**,0 strict losses in the scored subset. The clipping increase occurs under both the common0.989999 threshold and retained legacy0.99 threshold, with reference magnitude below0.9. Full case08 RR changes `0.157130107551`→`0.157152092706`; its full peak remains `1.98000001907`.

Every scored array is finite; every before/after latency readback is zero. No audio queue or delay was introduced. All frozen pins remained unchanged. No further candidate, retuning, reference-plugin load, production edit, hardware change, push or merge occurred.

[Scalar outcomes](SCALAR-SUMMARY.json) retain every scored window, all failed gates and exact coverage. [Source patch](SOURCE.patch) and [source manifest](SOURCE-MANIFEST.json) identify the implementation. Raw arrays and libraries remain private. The224 cached cases are seen development data; this result establishes neither fresh acceptance nor audible identity.
