Each complete edge has analog transfer N(s)/D(s), where N is the product of
three (s²+k_j z s+z²) and D is the product of three (s²+k_j g s+g²).
The k_j are the fixed reciprocal Butterworth Q values; z=pi*Hz/sampleRate,
g=z*ratio>0. The three upper-half-plane poles lambda_j are distinct for g>0.

At lambda_j, the j-th denominator factor vanishes. The matching numerator
factor equals (z-g)*(k_j*lambda_j+z+g). Dividing N(lambda_j) by D'(lambda_j)
therefore yields the analog residue given in the prospective plan, including
an explicit factor d=z-g. Cancelling d analytically defines finite Abar at
unity, without dividing a computed residue by a vanishing number.

Under s=(1-q)/(1+q), A/(s-lambda) equals
A/(1-lambda) + 2*A*q/((1-lambda)^2*(1-p*q)), p=(1+lambda)/(1-lambda).
Thus R=2*A/(1-lambda)^2. The combined constant is H(s=1), exactly the product
of the original three digital SOS b0 coefficients. The discrete transfer is
b0 + sum_j q*(R_j/(1-p_j*q)+conj(R_j)/(1-conj(p_j)*q)).

Combining each conjugate pair gives numerator c1*q+c2*q², where
c1=2Re(R), c2=-2Re(R*conj(p)), denominator 1-2Re(p)q+|p|²q². DF1 and DF2T
implement the same fixed transfer with different time-varying state meanings.
Output-modal stores R*x on injection; input-modal applies current R at output.
The fifth model stores Rbar*x and applies current d at output. Their frozen
transfers agree, but the coefficient-modulated operators need not agree.

All five replace the actual complete Shelf object, leaving the unused public
ShelfSection and all other DSP/wrapper code byte-identical to f0. No unity
wire/clearing branch, audio FIFO, fitted delay, or extra lookahead is present.
Zero-input modal states contract by |p| per step; this does not prove bounded
input/output response under arbitrary modulation or sonic agreement.
