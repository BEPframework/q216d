# Bounded feedback and recurring signals in Q216D v3

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026

Research note prepared with ChatGPT. The original four Lean files are preserved in the supplied baseline archive. Its README reports compilation by Claude with Lean 4.24.0. The new Feedback.lean is a separate, uncompiled draft. The following is a mathematical argument with executable checks, not a kernel proof of the Python implementation.

## Conclusion and domain

For the default December fixed-point v3 engine, starting from the standard initialization, each density magnitude remains below 7 and every R9 signal stays below 2.640. In particular the R9 clamp at 4 is never needed on this domain. The evolving signal state cannot become constant. Whether the aggregate density magnitude itself eventually becomes constant remains unresolved here. Magnitude refers to one density, not the final harmonic sum of all twelve.

These claims use the source with SHA-256 recorded in results.json, unbounded Python integer arithmetic, the default parameters, zero boost, constant clock increment and ordinary updates. They do not cover custom parameters, injected checkpoint changes, overflow in a port or an older engine. The finite-state argument excludes logging-only counters and an external hasher.

## 1. An invariant interval that does not assume the R9 cap

Set U = 2^32 and G = 2^60. Numbers in the derivation are raw integers unless stated otherwise. The multiplication operator rounds the product divided by U to nearest, half upward. It is monotone for a fixed nonnegative multiplier.

**Elementary bounds used by the engine.** In the sine/cosine helper the reduced angle has magnitude less than 0.79 G, so the reduced fixed-point square is less than G. Each successive series term has opposite sign or is zero, with nonincreasing absolute value. Indeed shifting its product with the square produces a magnitude no greater than the prior integer magnitude, and dividing with the sign reversed by an integer at least two preserves that bound. For magnitude greater than one it strictly decreases. At magnitude one a positive term terminates, while a negative term yields zero after sign reversal and division. Thus each alternating sum lies within its first term in absolute value. Permutation and sign changes preserve the bound G. Rounded sine and cosine have magnitude at most U.

In fexp the reduced nonnegative residual is below LN2_G. The positive integer series is termwise monotone in that residual. probe.py evaluates the upper endpoint LN2_G−1 with the same integer recurrence and checks that the sum is at most 2G. For a negative argument the exponent shift is at most −1, so the final result is at most U. At zero it is U. In R9 the geometric exponential argument is less than twice LN2_G in internal units, so the exponential is bounded by 4U. The spiral in R8 already has its own cap. The R1 escape loop returns a fraction in [0,1].

**R9.** Write its unclipped signal as B(t) + g(m), for previous density magnitude m and g(m) = floor((644245094 m + 2147483648)/4294967296). Applying the trigonometric bounds to the dynamic, information and entanglement terms, and the preceding exponential bound to the nonnegative geometry term gives

    1460288880 ≤ B(t) ≤ 6826604498.

The upper geometry calculation is mul(mul(mul(PHI_Q, 0.25_Q), 4U), 0.08_Q). See probe.py for the corresponding exact integer evaluations. If 0 ≤ m ≤ 7U then g(m) ≤ 4509715658. Hence the unclipped input is at most 11336320156, or 2.639442719 U, below 4U.

**Closing the induction.** Every lane has stability between zero and U, including the rounded observer mean. Multiplication by stability cannot increase the absolute magnitude of an integer signal. Signal computation uses the old pole and routing uses the new one. In each row below take the largest possible absolute signal of either source and the largest weight of either destination, even if a flip occurred. Each of the first four rows covers two lanes.

| Pair | Signal bound in real units, rounded up | Largest routing weight, nominal | Raw per-lane contribution bound |
|---|---:|---:|---:|
| R1/R9 | 2.640 | .30 | 3400896047 |
| R2/R8 | 2 | .20 | 1717986918 |
| R3/R7 | 1 | .50 | 2147483648 |
| R4/R6 | 1.151 | .50 | 2469606195 |
| R5 | 1 | .30 | 1288490189 |

R6 uses the upper bound (1.2 + .3) + (1.1 + .2) − (1.8 − .15) with Q32 constants. R7 is at most .75. R5 uses a nonpositive exponential argument. Twice the sum of the first four caps plus the fifth is 20760435805. Each rotated coordinate is bounded in absolute value by that total plus one unit, allowing for intermediate rounding and the final signed shift. Thus

    m_next² ≤ 2 × 20760435806²
            = 861991389710093739272
            < 903890459611768029184 = (7U)².

The initial density magnitude is zero. This closes induction for all updates independently of pole choices and noise realizations. The bound is conservative. It does not say that values close to 7 are reachable.

## 2. Direct gain is small, but a full update need not shrink differences

At the same time and parameters, for x ≤ y the direct gain satisfies 0 ≤ g(y) − g(x) ≤ ceil(3(y−x)/20). This follows from the floor difference inequality and 20 × 644245094 ≤ 3U. The full state transition also includes threshold decisions, optional random draws, changing weights and observer coupling.

Using the density-one checkpoint immediately before step 139 of seed 216, probe.py copies the row twice and replaces only its recorded magnitude with 714696137 and 714696138. The actual unmodified magnitude there was 166887874. The two next magnitudes are 1398040635 and 340210941. The sixth lane's pole differs, as does generator progress. A difference of one raw unit led to a difference of 1057829694 units, about 0.24630 in real units. This disproves a uniform shrinking bound for that scalar slice of the update with arbitrary stored magnitudes. Neither altered checkpoint is asserted reachable from initialization. This example does not prove chaos, irreversible divergence or failure of convergence on the initialized trajectories.

## 3. A recurring forcing signal, an active observer and a remaining open question

The time dependence admits an exact integer period multiple. Let P be

    U³ × TWO_PI_G × FOUR_PI_Q × TWO_PI_Q × div(TWO_PI_Q, 0.15_Q).

This huge number is a sufficient shift in step index. It is neither a minimal period nor a prediction of a practical recurrence time. Advancing by P increases raw time by P times the integer time increment. A rounded product by a fixed Q32 coefficient translates exactly when the input increment is divisible by U. It consumes at most one factor U from that increment. The time path to the first modular reduction or trigonometric argument uses at most three such products, including density scaling. In R1 the inner frequency coefficient is constant. R5 first reduces time modulo its period for the envelope. R8 and R9 reduce the spiral angle modulo FOUR_PI_Q. The remaining trigonometric calls reduce the shifted integer angle modulo TWO_PI_G. Each required modulus therefore divides the corresponding increment. Returning to the same time residue reproduces the same time-dependent formulas, without assuming the previous magnitude or the noise repeats.

For density one, define the **probe** to be R9 evaluated every step using the actual previous magnitude, including steps with no R9 lane. Direct exact evaluation at two residues gives, for every integer k ≥ 0,

- Step 12960 + kP has probe at least 6636766810, even at m = 0.
- Step 18360 + kP has probe at most 6171129218, even at m = 7U.

The recurring bands differ by at least 465637592 raw units, about 0.108415. This excludes a constant limit of the always-evaluated probe. It does not establish which residues have an active R9 lane. probe.py checks both endpoints at the original indices and after one and two shifts. The argument for all shifts is algebraic.

**An actual lane.** R5 is computed every step. At steps 1 + kP and 98 + kP its raw signals in density one are 4292253359 and −4244687928. Even at minimum observer stability its weighted contributions are at least 25753520 and at most −25468128 respectively. The first density's internal signal vector therefore cannot converge to a constant. Other terms can compensate in the aggregate.

**Eventual periodicity.** Sample the clock modulo P. The generator word, lane poles, observer labels, bounded integer stabilities, and bounded previous magnitudes have finitely many joint values. They determine the next such state for the default deterministic engine. Flip and compassion totals, raw step counters and logging outputs do not feed the update, apart from the clock residue already retained. A repeated reduced state must occur and then repeat forever. Thus density magnitudes eventually follow a finite cycle, possibly a constant one. This argument gives no useful burn-in estimate. It does not show a common attractor across seeds. The remaining scalar question is whether a reachable recurrent cycle has constant projected magnitude.

## 4. Reproduction and proof boundary

The Python run covered four seeds (216–219), 1000 steps each, 48000 density updates and 15067 active R9 evaluations. The largest observed density magnitude was 1.61212009 and largest active R9 signal 1.63089882. Of those active evaluations, 438 routed to R1. The maxima describe these samples only.

Run python probe.py PATH_TO_q216d_fixed.py from the extracted folder with assertions enabled. The script checks the engine hash before importing. The engine is in the replication folder of the earlier Q216D_Credit_Evidence.zip. The supplied baseline ZIP is preserved byte for byte. No additional engine copy is redistributed.

The new Feedback.lean targets the gain, inactive cap conditional on base and magnitude, pair bounds aggregation, norm bound, conditional induction and a recurring-probe nonconstancy implication. It imports Std. Run lake build inside the extension directory with Lean 4.24.0, then lake env lean Feedback.lean. This draft has not been compiled here. It does not formalize the Python bridge, trigonometric series, period construction, finite-state argument or R5 computation. Those are the written arguments above. Source and numerical checks were prepared with AI assistance. No external publication was made.
