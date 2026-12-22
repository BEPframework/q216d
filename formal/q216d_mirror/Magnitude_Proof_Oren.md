# Why the v3 density magnitude cannot become constant

Q216D research note · Nicolas B. Quiroz, MD · Itoshiro Zuna LLC · 14 December 2026
Working manuscript prepared with ChatGPT. This is a written proof for review. The accompanying Lean draft covers only the final integer implication and one example. The Python certificate tests are supplementary.

## Claim

Take the December v3 fixed-point engine with its 12 default frequencies, default representation parameters, clock offset zero, speed one, the standard initialization and unbounded Python integer arithmetic. Continue calling update with zero external boost. For **each** of the twelve densities, for **each** candidate raw magnitude m and every starting time, there is a later step at which that density's stored magnitude differs from m. The claim is seed independent.

The key is the actual order of rounding. One can select a future clock phase that makes every contributing signal nonnegative. At that phase it is possible to make the final integer projection skip a chosen magnitude for **every** allowed input total. No prediction of future poles or random draws is needed.

Since the stored magnitude is on a fixed grid, convergence to any real constant would imply eventual equality to one grid value. The claim rules out both. It does not rule out long flat intervals, periodic motion or variation below instrument precision. This is about each density separately, not the harmonic sum across densities or a continuous real-arithmetic version of the model.

## 1. The final calculation

Let U = 2^32, G = 2^60 and M = 3622009729038561421, the engine's Q60 value of π. Let T be the signed integer sum of the contribution groups just before rotation, and C,S the integer cosine and sine returned by _sincos_g. The source first rounds the Q60 product down to Q32 scaling, then shifts by 32. Combining the floors gives exactly

    x(T) = floor((T C + 2^27) / G)
    y(T) = floor((T S + 2^27) / G)
    H(T) = floor(sqrt(x(T)^2 + y(T)^2)).

In particular, the additive correction in each coordinate is 2^-33, not 1/2. At positive C,S, H is nondecreasing for all nonnegative integer T. If H(N) < m and H(N+1) > m, no such T can produce m. The integer step from N to N+1 is essential.

## 2. Reachable pairs of clock phases

Write D = 68719477 for DT, F for a density's raw frequency multiplier, and A = 51539608 for the raw rotation coefficient 0.012. Look only at steps n = U² k. At these steps both multiplications are exact. Scaled time is U D F k and the rotation argument is A D F k, in Q32. The wave argument is twice the scaled time. After conversion to Q60 and reduction modulo 2M the two angles have raw residues 2j and 2h, where

    j = (2^27 A D F k) mod M
    h = (L j) mod M
    L = (2U / A) mod M = 2576168321121203702.

Division in the last line is modular inversion. Direct integer checks in skip.py show gcd(A,M) = 1 and gcd(2^27 A D F,M) = 1 for each of the 12 F values. Every j therefore occurs, and recurs on adding U² M to n. This only repeats the two angles. No assumption is made that the rest of the engine repeats.

The maximum circular gap between the 64 residues iL mod M, for i from 0 through 63, is 76870397344381191, strictly less than M/16. Adding a constant modulo M preserves circular gaps. Thus **every block of 64 consecutive j** contains a j for which

    M/32 ≤ h ≤ 3M/32.

This forces the wave angle 2h/G into approximately [π/16, 3π/16]. At the same time j can be chosen within 64 grid indices of any desired rotation angle. The rotation error is at most 128/G radians by starting at the floor of the desired angle times G/2. The exact gcd and gap checks require only 12 and 64 integers respectively.

## 3. Why T must be positive at the selected phases

We select rotation angles slightly below π/4. Their raw sine and cosine fractions lie strictly between .70 and .72, as justified below. The wave angle is in the first octant. Its sine is positive and its cosine exceeds 1/2. Hence R2, R3, R4 are nonnegative. R1, R6 and R8 are nonnegative by construction, R7 is positive, and all R9 terms are nonnegative at these phases because the previous magnitude is nonnegative. This remains true when a pole flips between computing the signal and selecting its output weight.

R5 is always evaluated. Its damping exponent is between −ln(2) and zero, including all possible values of its independent clock remainder. In the integer implementation the exponential range shift is −1 or 0 and the positive series starts at G. Its envelope is at least U/2, so R5 is at least U/4. Its stability is at least 85899346 since the eight clipped stabilities are averaged with rounding. Its dynamic weight is 1288490189. The two rounded multiplications give a contribution greater than 6000000 raw units. Therefore T > 6000000 regardless of the poles and noise.

For the upper bound use the actual R9 cap of 4. The bounds for one lane in pairs 1/9, 2/8, 3/7, 4/6 are respectively about 1.20, .40, .50 and .575 real units, with the center at .30. Each uses the largest possible source signal and the largest destination weight within the pair. The exact integer sum in skip.py is less than 6U. This argument does not need the earlier uncapped feedback theorem.

For completeness the trigonometric series after range reduction have decreasing, alternating absolute terms bounded by their first terms. In the integer recurrence a signed right shift of the product with the reduced squared angle cannot increase absolute size, and each denominator is at least two. A term of absolute size one terminates within two more iterations. Thus absolute sine and cosine are at most G. The exponential series at residual LN2_G−1 bounds all smaller nonnegative residuals by monotonicity and sums to at most 2G, checked by integer recurrence. This gives an R5 envelope at most U after its shift, with exponent zero handled directly.

At these phases x and y are positive and at most .72 times 6U plus one. Hence 1000000 < H(T) < 7U. This excludes every candidate outside the interval [1000000,7U) at arbitrarily late times. For those cases any of the angles constructed below suffices.

## 4. Constructing a gap for every interior integer

Fix 1000000 ≤ m < 7U, and put N = m+1. We first construct an ideal unit direction (c,s). Its scaled coordinates Nc and Ns will both be near an integer plus 7/8.

Set q = floor(√2 N) − 2, W = q + 7/4, and d₀ = sqrt(2N² − W²). Choose an integer d of the same parity as q within 1 of d₀. Let V = sqrt(2N² − d²). Define

    c = (V+d)/(2N),    s = (V−d)/(2N).

Then c²+s² = 1 and c > s > 0. Since 1/4 ≤ √2 N − W < 5/4, we have .83√N < d₀ < 1.89√N. In particular d < 1.9√N, V and W both exceed 1.4N, and

    |V − W| = |d² − d₀²| / (V + W)
            ≤ (2d₀+1)/(2.8N) < .002.

It follows that Nc differs from (q+d)/2 + .875 by less than .001. The analogous statement holds for Ns with (q−d)/2. Both halves are integers. Also .70 < c,s < .72 with ample margin, since V/N = sqrt(2−(d/N)²) and d/N < .0019.

Write the ideal angle as θ = π/4 − arcsin(d/(√2 N)). Its distance below π/4 exceeds 0.000003 radians for this N range, so the small phase adjustment from section 2 leaves the first octant unchanged. Choose a reachable rotation within 128/G of θ satisfying the wave condition.

## 5. Precision margin for the engine's sine and cosine

In this octant the code uses the raw reduced angle directly. The following loose error estimate is sufficient. Scale the integer terms by G and compare with the Taylor terms at the actual argument r, 0 < r < .79. The stored multiplier differs from r² by less than 1/G. In a single term update the product floor and signed division floor add at most 1/G divided by the denominator plus 1/G. With absolute terms at most one, the next term error is at most half the previous error plus 2/G. Both starting terms are exact, so each term error is at most 4/G.

At term index 12 the exact absolute terms are bounded by 1/24! < 1/G. The integer term is thus at most 5 raw units. Subsequent denominators exceed 500, so the next term has magnitude at most one, followed by termination within two steps. The alternating real tail after term 12 is below 1/G. Summing errors yields less than 100/G per coordinate, including any early termination (extend zero terms by zero). With the clock adjustment and the unit Lipschitz bound on sine and cosine, both |C/G−c| and |S/G−s| are less than 228/G. Even multiplied by N+1 ≤ 7U+1 the error is below .00001.

## 6. The skipped value

Let a=(q+d)/2 and b=(q−d)/2. At total N the two pre-floor coordinates including the tiny rounding correction lie in (a+.87,a+.88) and (b+.87,b+.88). At N+1 they gain between .70 and .72 each. Consequently

    (x(N),y(N))     = (a,b)
    (x(N+1),y(N+1)) = (a+1,b+1).

Because Nc−a and Ns−b are both between .874 and .876, a < (N−1)c and b < (N−1)s. Their norm is strictly below N−1 = m. Meanwhile a+1 > Nc and b+1 > Ns, so the second norm is strictly above N. Its floor is at least N = m+1. Monotonicity excludes m for every nonnegative integer total.

Combining sections 2–6, every proposed magnitude has a recurring exclusion phase for each density. An eventual constant would have to survive that phase, a contradiction.

## 7. Meaning and limits

The sufficient step spacing U² M is 66814286504060421737685241115585806336. It is a recurrence multiple for the two selected clock angles, not an observed trajectory length or a minimal period. The proof exploits the discrete final projection. It gives no useful engineering time horizon and no macroscopic lower bound on sustained variation. It does not prove chaos, superior performance, physical plasma behavior, or the corresponding result in a floating-point implementation. Combined with the earlier finite-state argument, each density's stored magnitude has an eventual period greater than one.

## Reproduction

The attached v3 baseline is preserved unchanged. The engine source is not redistributed in this package. Use q216d_fixed.py from the earlier replication package with SHA-256 b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b.

    python skip.py PATH_TO_q216d_fixed.py 250000

The program constructs example phases by an approximate inverse-angle search and accepts them only after exact integer checks. It checks ten selected targets across all densities at a witness step and one recurrence later, plus 250000 seeded draws for density one. For extreme targets it uses the same interior rotation as for m = 1000000 and checks the independent bounds. It samples targets, not trajectories. The universal part is the analytic construction above. The conditional Lean draft in extension is separate from the previously verified files and has not been compiled here. It does not prove the modular reachability, positivity, analytic angle construction or series estimates.

### Quick review without engine access

Run `python check_certificates.py` with Python 3.9 or newer from the extracted directory. This verifies the saved phase and projection calculations with a separate first-octant series implementation. The ten examples include three targets excluded by the lower bound. It does not independently establish the bound on T. The larger random test requires the original engine.

For example, take m = 4294967296 (exactly 1.0). For the same rotation, the hypothetical totals 4294967297 and 4294967298 give radii 4294967295 and 4294967297. These totals are adjacent inputs to the same projection, not consecutive observations of a run.

For the new partial Lean draft, enter the extension directory and run `lake build` with Lean 4.24.0. Verification of the five baseline files was reported separately in the supplied archive.
