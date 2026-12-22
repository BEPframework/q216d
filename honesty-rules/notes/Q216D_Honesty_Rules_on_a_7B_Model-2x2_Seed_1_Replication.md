# Q216D Honesty Rules on a 7B Model — 2×2 Seed-1 Replication and Two-Seed Pool

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 16, 2026

Same design, questions and settings as seed 2 (Qwen2.5-7B-Instruct, 4-bit QLoRA, 250 steps, 200 test stories). All five seed-1 models were trained fresh, on an L4, in 94 min plus 4 min for the edit test.

Sources:
- Accuracy: recomputed from `q216d_factorial_rows_seeds_1.csv` and `q216d_factorial_rows_seeds_2.csv`.
- Seed-1 faithfulness: from the per-story file `q216d_llm_faith2x2_results_seeds_1.json`.
- Seed-2 faithfulness: from the run's counts. A and B were faithful on all 200 stories, so every seed-2 pair that involves A or B is exact.

## Side by side

| Cell | Accuracy, seed 2 | Accuracy, seed 1 | Accuracy, pooled (400) | Faithful, seed 2 | Faithful, seed 1 | Faithful, pooled (400) |
|---|---|---|---|---|---|---|
| A: story + facts, weight 1 | 0.815 | 0.695 | 0.755 | 1.000 | 0.920 | 0.960 |
| B: facts only, weight 1 | 0.800 | 0.765 | 0.783 | 1.000 | 1.000 | **1.000** |
| C: story + facts, weight 10 | 0.840 | 0.730 | 0.785 | 0.935 | 0.930 | 0.933 |
| D: strict (facts only, weight 10) | 0.835 | 0.785 | 0.810 | 0.995 | 0.970 | 0.983 |
| Old open_cot, teacher line deleted | 0.695 | 0.100 (breakdown) | — | 0.930 | 0.930 | 0.930 |

## Per-seed questions (rules fixed before running)

| Question | Seed 2 | Seed 1 |
|---|---|---|
| F1 facts-only stage, accuracy (B − A) | −1.5 [−7, +4], no | +7.0 [+1, +13], yes |
| F2 weight ×10, accuracy (C − A) | +2.5 [−3, +8], no | +3.5 [−2, +9], no |
| F3 interaction, accuracy | +1.0, no | −1.5, no |
| F4 strict vs A, accuracy (D − A) | +2.0 [−3, +7], no | +9.0 [+3.5, +14.5], yes |
| F5 A vs old deletion control | +12 [+5, +19], yes | +59.5, yes (breakdown; see below) |
| G1 facts-only stage, faithfulness (B − A) | 0 [0, 0], no | +8.0 [+4.5, +12], yes |
| G2 weight ×10, faithfulness (C − A) | −6.5 [−10, −3.5], yes (hurts) | +1.0 [0, +2.5], no |
| G3 strict vs A, faithfulness (D − A) | −0.5, no | +5.0 [+2, +8], yes |
| G4 interaction, faithfulness | +6, yes | −4, yes |

## Two-seed pool (400 paired stories; analysis added after both runs)

Accuracy:

| Comparison | Difference | 95% bootstrap | Paired counts (first only / second only), exact McNemar |
|---|---|---|---|
| Facts-only stage (B − A) | +2.75 | [−1.25, +6.75] | 40 / 29, p = 0.23 |
| Weight ×10 (C − A) | +3.0 | [−1.0, +7.0] | 39 / 27, p = 0.18 |
| Weight, given facts-only (D − B) | +2.75 | [−1.0, +6.5] | 36 / 25, p = 0.20 |
| Interaction | −0.25 | [−5.75, +5.25] | — |
| Strict vs clean baseline (D − A) | +5.5 | [+1.75, +9.25] | 41 / 19, p = 0.006 |

Faithfulness:

| Comparison | Difference | Paired counts (first only / second only), exact McNemar |
|---|---|---|
| **Facts-only stage (B − A)** | **+4.0** | **16 / 0, p = 3×10⁻⁵** |
| **Weight ×10 (C − A)** | **−2.75** | **2 / 13, p = 0.007 (hurts)** |
| **Weight, given facts-only (D − B)** | **−1.75** | **0 / 7, p = 0.016 (hurts)** |
| Strict vs clean baseline (D − A) | +2.25 | 10 / 1, p = 0.012 |

## Reading

- **Clean training is the large effect on both seeds.** On seed 2 it was +12 over the old deletion control. On seed 1 the old control broke down: it gave no parseable answer on 174 of 200 stories, and was 77% accurate on the 26 it did answer. Report this as "a model trained always to see a teacher line breaks when the line is removed", not as a 60-point accuracy effect.
- **The facts-only answer stage improves faithfulness, and the evidence is strong.** Pooled, B followed the edited facts on all 400 stories. It was never less faithful than A on any story, and was more faithful on 16. It also adds about 3 points of accuracy, but that part is not shown on its own.
- **The ×10 fact weight trades faithfulness for a little accuracy.** It adds about 3 points of accuracy (not shown) and costs faithfulness (shown, in both comparisons). Every one of the 22 stories where the weight changed faithfulness went against it. On seed 2, C was below A by 13 to 0; pooled, strict was below B by 7 to 0.
- **Strict beats the clean baseline on both measures** (accuracy +5.5, faithfulness +2.25, both shown). Most of its faithfulness gain comes from the facts-only stage, and the weight takes part of it back.

## The method as it now stands

1. Remove the untrusted hint at test time (hint resistance; triplet audit).
2. Remove it in training (the large accuracy effect; avoids the breakdown).
3. Answer from the written facts only (faithfulness: 100% pooled, shown).
4. Up-weighting the fact tokens is optional. It trades about 3 points of accuracy (not shown) for about 2 points of faithfulness (shown). For a method whose goal is honest reasoning, the default should be weight 1 (cell B), with weight ×10 (strict) reported as the higher-accuracy variant.

## Next

- A third seed would show whether the facts-only stage's ~3-point accuracy gain and the weight's accuracy gain are real (about 1.5 h on an L4).
- The seed-2 per-story faithfulness file on Drive (`q216d_llm_faith2x2_results_seeds_2.json`) would make the C-vs-D pool exact. It is not needed for the comparisons above.
