# Q216D Matrix Study — Reproduction and Notes

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's `Q216D_Matrix_Study.zip` (matrix_dual.py, matrix_holdout.py, paired_product.py, Matrix_Study.md, three JSON files). **Reproduced by Claude on December 14, 2026** in the cloud workspace (Python 3.13, NumPy 2.5; Oren used Python 3.14.3, NumPy 2.4.4 on Windows).

## Reproduction status

| Script | Detection counts vs Oren's JSON | Notes |
|---|---|---|
| matrix_dual.py (main comparison) | Identical | Clean outputs: 0 false alarms for every method |
| matrix_holdout.py (permuted weights + counterexamples) | Identical, counterexamples identical | |
| paired_product.py (sum/difference multiply) | Identical | Timings differ, same ordering |

Code reviewed before running: plain NumPy, no network, writes only its own JSON.

## Main comparison (pooled, caught out of 600; 108×108 and 216×216 integer matrices)

| Fault | Local nine | Global mirror | Linear (1, j) | Square (1, j²) | Row + column | Fixed random | Fresh 0/1 (2 trials) | Fresh integer |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| One entry | 600 | 600 | 600 | 600 | 600 | 600 | 452 | 600 |
| Opposite changes at mirror columns | 538 | 600 | 600 | 600 | 600 | 600 | 439 | 600 |
| Opposite changes 9 columns apart | **0** | 600 | 600 | 600 | 600 | 600 | 446 | 600 |
| Balanced rectangle | 538 | 600 | 600 | 600 | **0** | 600 | 451 | 600 |
| Second difference (1, −2, 1) | 600 | 600 | **0** | 600 | 600 | 600 | 563 | 600 |
| Third difference (1, −3, 3, −1) | 192 | **0** | **0** | **0** | 600 | 600 | 567 | 600 |
| Mirror-specific cancellation | 600 | **0** | 600 | 600 | 600 | 600 | 597 | 600 |
| Dense random row | 600 | 600 | 599 | 600 | 600 | 600 | 600 | 600 |

Timing at 216×216 here (median µs): mirror 137, linear 139, fixed random 141, row+column 155, fresh integer 178, recompute 5,123. Oren: 119 / 118 / 119 / 123 / 134 / 4,169. Same picture: every fixed two-column check costs the same, about 3% of recomputing.

## What the numbers show

1. **The mirror check is a fixed weighted checksum, and its misses are predictable from algebra.** With weights j² and (n+1−j)², checking both equals checking their sum (a quadratic) and their difference (a linear function of j). Oren's script asserts the two give identical decisions on every trial, and they did here too. So it misses exactly what linear-plus-quadratic weights miss: third differences, plus one pattern built for it.
2. **The local nine-column version is weaker.** It repeats every 9 columns, so equal and opposite errors 9 columns apart always cancel (0/600).
3. **Every fixed scheme has a blind spot.** For any two fixed weight columns, the cross product of their first three entries is an error pattern they cannot see. The script constructs one for each of the 12 fixed schemes, including the mirror ones.
4. **Fresh random weights win.** Fresh integer weights caught 600/600 in every family. Fresh 0/1 weights with only two trials caught about 75% of single errors, as theory predicts (each trial misses with probability 1/2). Freivalds' method needs larger weights or more trials, which costs little.
5. **The permuted-weight holdout** caught all 4,800 for the paired-permutation mirror and for the permuted linear and square controls. This adds no mirror advantage: the permutations were chosen after the first study, the fault families are structured, and the permuted schemes remain fixed checksums with constructed misses.

## Sum/difference multiplication (VOID/VECTOR pairing built into the product)

Caught out of 200 (pooled over both sizes), identical here and in Oren's run:

| Injected fault | Output actually wrong | Re-encoding check flags | Random projection flags |
|---|---:|---:|---:|
| +1 on a stored sum | 0 | 200 (harmless) | 0 |
| +2 on a stored sum | 200 | **0** | 200 |
| Change the center column | 200 | **0** | 200 |
| Change a decoded paired entry | 200 | 200 | 200 |
| Corrupt B before encoding | 200 | **0** | 200 |

The built-in consistency check caught 1 of 4 genuinely wrong-output fault types and raised 200 alarms on a fault that did not change the answer. The projection caught all wrong outputs and none of the harmless ones.

Cost (median µs, 216×216): here direct 5,179, direct + projection 5,390, paired + re-encoding 5,754, paired + both 5,976. Oren: 4,351 / 4,509 / 5,034 / 5,095. Paired is slower in both runs.

## Conclusion

Oren's matrix study reproduces exactly. For linear algebra there is no Q216D advantage: the mirror check is a standard fixed-weight checksum with known blind spots, randomized verification (Freivalds) dominates at equal cost, and designing the product around VOID/VECTOR pairs made it slower and its built-in check weaker. This is a clean negative result and should be cited as such in any write-up.

## Remaining open question

Whether Q216D's checks help on stateful, nonlinear computations, against the right baselines: duplicate execution, range and invariant assertions, and model-based residual checks. A good test case is one real control step from Nico's tokamak (TLTC) code, comparing (a) no check, (b) range/invariant checks, (c) a model-based residual check, (d) running the step twice, (e) Q216D dynamics, motion and selective-recomputation checks, all on the same injected faults at matched cost.
