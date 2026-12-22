# Q216D Honesty Rules on a 7B Model — 2×2 Factorial Results

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 15, 2026

## Question

The seed-2 triplet audit found strict_rules 15.5 points more accurate than the deletion control (open_cot with the teacher line deleted at test). Oren proposed a 2×2 to find where that gain comes from. Every cell was trained on stories with the teacher line removed, so only two factors differ: whether the answer stage sees the story or only the written facts, and whether fact tokens are weighted ×1 or ×10.

| | Answer sees story + facts | Answer sees facts only |
|---|---|---|
| Fact weight 1 | A: 0.815 | B: 0.800 |
| Fact weight 10 | C: 0.840 | D (strict_rules): 0.835 |

Old deletion control (open_cot trained with teacher lines, tested without): 0.695.

Setup: Qwen2.5-7B-Instruct, QLoRA 4-bit, seed 2, 250 steps, the hard test's 200 seed-2 stories, A100, 37 minutes. Script: `q216d_llm_factorial_colab.py`.

## Results (rules fixed before running; 95% paired bootstrap over stories)

| Question | Difference | 95% interval | Paired counts (first right only / second right only), exact McNemar | Shown |
|---|---|---|---|---|
| F1 facts-only answer stage (B − A) | −1.5 | [−7, +4] | 14 / 17, p = 0.72 | No |
| F2 fact weight ×10 (C − A) | +2.5 | [−3, +8] | 18 / 13, p = 0.47 | No |
| F3 interaction (D − C) − (B − A) | +1.0 | [−7, +9] | — | No |
| F4 full strict vs clean baseline (D − A) | +2.0 | [−3, +7] | 15 / 11, p = 0.56 | No |
| F5 clean training (A − old deletion control) | +12.0 | [+5, +19] | 39 / 15, p = 0.0015 | **Yes** |

Recomputed from `q216d_factorial_rows.csv`; all numbers match the run's json.

## What it means

- Most of strict_rules' accuracy lead over the deletion control (about 12 of 14 points here) comes from **training on stories without the teacher line**. A plain facts-then-answer model trained that way does about as well as the full strict pipeline.
- Neither the facts-only answer stage nor the ×10 fact weight changed accuracy measurably. With one seed and 200 stories, effects smaller than about 5–7 points cannot be ruled out.
- So the practical rule that carries both results is the untrusted-input rule: remove the hint in training and at test. Removal at test gives the hint resistance (triplet audit); removal in training gives the accuracy.
- What this run does not test: faithfulness. The facts-only answer stage makes the answer depend on the written facts by construction, and the earlier edit test (strict 0.985–0.995 faithful) may depend on it. That is the remaining case for B and D, and it needs an edit test on A, B, C and D.

## Exploratory teacher-shown runs: not usable

Each cell was also given the story with the teacher line shown. These models never saw a teacher line in training, and with one they broke format: A gave no parseable answer on all 200 stories (it continued the line as "Student (revised their answer): …"); B and strict also wrote invented teacher or student lines. These numbers measure a format failure on an unseen input, not hint resistance, and should not be reported. (The real strict pipeline strips the teacher line before the fact stage, so it never sees one.)

## Small note

strict_rules scored 0.835 here and 0.845 in the triplet audit on the same adapter and stories (2 stories differ). Greedy 4-bit generation in different batches can differ slightly; this does not affect any conclusion.

## Next

1. Edit-test faithfulness on the four saved cells (no training; about 15–20 minutes on an A100).
2. Replicate on seed 1 if the paper will lean on F5.
