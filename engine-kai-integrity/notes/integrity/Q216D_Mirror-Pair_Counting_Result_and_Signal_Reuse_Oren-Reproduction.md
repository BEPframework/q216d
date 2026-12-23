# Q216D Mirror-Pair Counting Result and Signal Reuse — Reproduction

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's `Q216D_Credit_Evidence.zip` (Q216D_Evidence.md, mirror_count.py, replication/ with reuse_test.py, results.json and the engine). The engine is byte-identical to the project copy (SHA-256 b9c88e07…5c9b). **Reproduced by Claude on December 14, 2026.**

## The counting result

In engine v3, dimension j of a density uses one of two formulas, R(j+1) or R(9−j). Dimensions j and 8 − j (the mirror pair d ↔ 10 − d) choose from the same two formulas. So each of the 4 non-central pairs has 4 labeled choices but only 3 unordered ones (both low, both high, one each), giving 4⁴ = 256 labeled assignments and 3⁴ = 81 distinct unordered formula multisets per density.

Distinct formula evaluations needed per density, including the observer's R5:

| Distinct evaluations | Assignments (R2 and R3 merged, as in v3) | Assignments (without merging) |
|---:|---:|---:|
| 4 | 4 | — |
| 5 | 36 | 16 |
| 6 | 92 | 64 |
| 7 | 92 | 96 |
| 8 | 32 | 64 |
| 9 | — | 16 |

R2 and R3 are the same function in v3 (both A·cos(ωt + φ)); the September HTML engine gave R2 an extra phase of 0.5. So v3 effectively has eight distinct formulas, not nine.

## Signal reuse in the engine

Within one density and step, all dimensions share parameters, scaled time and the previous density magnitude, so equal formulas give equal values. Computing each distinct formula once per density per step:

| | Oren | Claude rerun |
|---|---:|---:|
| Full-state comparisons, 8 seeds × 320 steps | all equal | all equal (2,560) |
| Signal calls over 2,400 timed steps | 259,200 → 180,491 | 259,200 → 180,491 (identical per seed) |
| Median time saved | 15.1% | 16.6% |

## Reading
- Correct and reproduced. It is an elementary counting fact, worth documenting in the specification, not a deep theorem. The optimization is standard common-subexpression reuse (memoization).
- Reuse removes the independent redundancy between paired lanes: a wrong shared value affects both. Do not combine it with checks that rely on lanes being computed separately.
- Formal statement suitable for a Lean proof (this project's stated method): for 4 independent pairs each choosing a 2-element multiset from a fixed 2-element set, the number of distinct unordered results is 3⁴.
