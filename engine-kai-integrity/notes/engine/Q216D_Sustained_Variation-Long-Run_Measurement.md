# Q216D Sustained Variation — What Drives It

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Question (Oren): is there an explicit ε, well above rounding precision, such that each density's magnitude keeps varying by at least ε forever? And does the variation come from the dynamics or from rounding?

**Update (evening of December 14):** answered under a stochastic model by Oren's sustained-variation proof (≥ 1.11, probability 1 with independent random draws), reviewed and reproduced by Claude; see section 5 and `formal/q216d_mirror/README.md`. Section 2's attribution is corrected there too: the driver is the stability restoration, not the pole switch.

## 1. Measured variation (engine v3 unmodified)

Seeds 216–219, 20,000 steps each, steps 2,000–20,000, all 12 densities:

| Seed | Magnitude range | Smallest range in any 500-step window (worst density) | Median window range | Lowest stability seen |
|---|---|---:|---:|---:|
| 216 | 0.000 – 1.502 | 0.599 | 0.876 | 0.020 |
| 217 | 0.000 – 1.393 | 0.568 | 0.892 | 0.020 |
| 218 | 0.000 – 1.453 | 0.569 | 0.894 | 0.020 |
| 219 | 0.000 – 1.454 | 0.611 | 0.903 | 0.020 |

## 2. Controls: which ingredient drives it

Engine settings `speed` (clock) and `sigma` (noise) used as provided; flips switched off by setting the flip probability constant P_FLIP to 0 in a reloaded copy (this removes the pole switch and the +0.55 restoration together). Seed 216, 6,000 steps, steps 1,000 onward.

| Setting | Smallest 500-step window range | Median window range | Flips | Magnitude range |
|---|---:|---:|---:|---|
| Normal engine | 0.624 | 0.881 | 10,186 | 0.000 – 1.370 |
| Flips off | 0.194 | 0.321 | 0 | 0.000 – 0.515 |
| Clock frozen + noise off (flips on) | 0.533 | 0.675 | 8,859 | 0.172 – 1.105 |
| Clock running, noise off, flips off | 0.031 | 0.036 | 0 | 0.000 – 0.047 |
| Clock frozen, noise off, flips off | 0.000 | 0.000 | 0 | constant 0.109 |

**Reading (corrected).** The variation comes from the flip event, not from rounding and not mainly from the clock. Oren then separated the two parts of a flip (clock frozen, noise off, 192 windows each; reproduced exactly by Claude): median window range 0.658 with both, 0.709 with the pole switch disabled but restoration kept, 0.030 with restoration disabled but the switch kept, ~0 with both disabled. **The +0.55 stability restoration is the driver;** the VOID/VECTOR pole switch itself contributes little in this regime. Mechanism: signals drain stability; below 0.22 a lane may "flip" and its stability is reset upward by 0.55 (a drain-and-reset cycle). Without restoration, stabilities sink to the 0.02 floor and the magnitude fades.

## 3. Proven lower bound in every forcing cycle

**Lemma (written proof; checked on the engine).** At a step where a density's wave angle a = 2·ts (Q32) lies in the first octant (fcos(a) ≥ fsin(a) ≥ 0), the density magnitude is at least 0.15 × the observer's stability s̄ after that step.

Proof sketch. R2 = R3 = fcos(a) ≥ 0, R4 = fsin(a) ≥ 0; R9's dynamic term uses the same angle and its other terms are nonnegative; R1, R6, R8 ≥ 0 and R7 ≥ 0.25. R5 = envelope × fcos(a) ≥ 0.730 × 0.707 = 0.516. Every contribution is a nonnegative signal times a nonnegative stability times a nonnegative weight (also on flip steps), so the total is at least the observer's 0.3 × R5 × s̄ ≥ 0.155 s̄; the rotation preserves the norm up to a few raw units. Such steps occur for about a dozen consecutive steps in every forcing cycle (about 98/F steps).

Engine check (seeds 216–217, 10,000 steps): 30,162 qualifying steps, 0 violations; smallest ratio 0.217.

## 4. Why a state-uniform ε is impossible

Every contribution scales with stability, and a state with all stabilities near the 0.02 floor shrinks every swing; nothing deterministic forbids lingering there. Hence the probabilistic formulation below.

## 5. Result (Oren, reviewed and reproduced by Claude)

With every random() call an independent uniform draw: with probability 1, each density's magnitude jumps by more than 1.11 between consecutive steps infinitely often, so limsup − liminf ≥ 1.11, and every lane flips infinitely often. Construction: a 27-update block forces all stabilities to the floor with low labels, then flips all eight lanes at once; both endpoint readings depend only on the clock. Block probability ≥ 2^-1512 given any past. Not established for the deterministic SplitMix64 stream; the constructed events are far too rare to explain the everyday fluctuations measured in section 1.
