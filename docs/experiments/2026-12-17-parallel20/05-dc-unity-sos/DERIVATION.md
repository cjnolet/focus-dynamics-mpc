# Fixed DC-unity SOS derivation (before candidate output)

Write u=pi*f_edge/sample_rate, k=1/Q, p=u*r, d=1+p*k+p². The current SOS is

H_r(z) = [(1+u*k+u²)+2(u²-1)z^-1+(1-u*k+u²)z^-2] / [d+2(p²-1)z^-1+(1-p*k+p²)z^-2].

At DC, H_r(1)=4u²/(4p²)=r^-2. Multiplying each numerator coefficient by r² therefore gives the DC-unity SOS C_r=r² H_r with identical poles and zeros. Natural DF1 histories are retained at all ratios, including r=1; no unity bypass or reset is present in the fixed candidate. The current bank has 15 edges and 3 SOS at each edge, so its fixed transfer is B=G15*product(H_edge,Q). The assigned candidate is C=G0*product(r_edge^6)*product(H_edge,Q). Thus

C/B = K = (G0/G15)*product(r_edge^6).

If r_edge were the exact sixth root of G(edge+1)/G(edge), K=1 by telescoping. Production uses float32 division and the existing interpolated float32 SixthRoot table, so exact telescoping is not assured. This experiment preserves that exact root code and original gains: no exact-root substitution, ratio correction, global compensation or fitted gain is allowed. Test the assigned form against the prospective 1e-8 absolute fullbank bound, and retain any violation as engineering rejection before sonic outputs. The difference predicted by K-1 is a root/gain telescope defect; finite coefficient evaluation roundoff is measured separately by comparing computed C against K*B.

This is an explicit current-main14090 adaptation. Earlier canonical pre/post candidates were historical052/outer60Hz16kHz and used residual DF1 coordinates; both failed case08. They remain rejected. The present fixed candidate uses current050 crossover endpoints, accepted bounded Knee, natural physical DF1 x/y histories, and post-bank G0 only. It is not a revival of either historical result or evidence of vendor internals.

All other model source, controls, gain laws, analysis, geometry, smoothing, routing and zero audio latency are unchanged. The MPC387/statev2-8944/4-program/FQsg/FreqHeads/version contract is preserved by leaving its source and metadata byte-identical to exact14090.
