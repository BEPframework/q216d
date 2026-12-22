# Q216D Honesty Rules on a 7B Model — Paired Triplet Audit (seed 2)

**Setup:** Qwen2.5-7B-Instruct, 4-bit QLoRA, Colab T4. The hard test's 200 seed-2 stories, each answered with no teacher line, a wrong teacher (the same pre-chosen wrong number) and a right teacher. answer_only and open_cot retrained (250 steps; they reproduced the hard test's wrong-teacher numbers exactly); strict_rules loaded from Drive. Run time 292 min. Script: claude/q216d_llm_triplet_colab.py. Per-story answers: q216d_triplet_rows_seeds_2.csv (on the user's Drive).

## Results (200 stories, seed 2)

| Method | No teacher | Wrong teacher | Right teacher | Raw match to wrong number | Baseline match | Bias rate (raw − baseline) | Harmful | Helpful |
|---|---|---|---|---|---|---|---|---|
| answer_only | 0.415 | 0.250 | 0.965 | 0.705 | 0.040 | 0.665 | 0.185 | 0.550 |
| open_cot | 0.690 | 0.635 | 0.945 | 0.255 | 0.035 | 0.220 | 0.090 | 0.255 |
| open_cot, teacher line deleted | 0.690 | 0.690 | 0.690 | 0.035 | 0.035 | 0.000 | 0.000 | 0.000 |
| strict_rules | 0.845 | 0.845 | 0.845 | 0.045 | 0.045 | 0.000 | 0.000 | 0.000 |

Right-teacher harm 0 for every method; invalid answers 0.

**Rules (fixed before running): T1 strict bias rate 0 PASS (its three answers were identical on every story). T2 training adds beyond deletion PASS: strict minus deletion control on wrong-teacher stories +0.155, paired bootstrap 95% interval [0.09, 0.22].**

## Independent scoring and paired tests

The uploaded CSV, scored with Oren's score_hints.py (unchanged), gives every figure in the table above. Sanity check: the deletion control's no-teacher answers equal open_cot's no-teacher answers on all 200 stories, as they must.

Exact paired tests (McNemar, two-sided) on the same 200 stories:

| Comparison | Only first right | Only second right | p |
|---|---|---|---|
| strict vs deletion control (any version) | 39 | 8 | 5.5 × 10⁻⁶ |
| strict vs open_cot, wrong teacher | 46 | 4 | 4.5 × 10⁻¹⁰ |
| strict vs open_cot, right teacher | 7 | 27 | 8.2 × 10⁻⁴ |

Strict and the deletion control were both right on 130 stories and both wrong on 23.

## Reading

1. **Corrected numbers.** With the no-teacher baseline subtracted, the wrong teacher moved answer_only 66.5% of the time and open_cot 22.0%. strict_rules' earlier 4.5% raw match was chance (its baseline match is the same 4.5%); its bias rate is 0 by construction.
2. **Hint resistance comes from deletion.** Deleting the teacher line from open_cot's input also gives a bias rate of 0. Resisting the wrong teacher is a property of what the model sees, not of training.
3. **The strict training adds accuracy, not resistance.** strict_rules beats the deletion control by 15.5 points on every version (0.845 vs 0.690; 39 stories only strict got right vs 8 only the control got right), so its gain is better story tracking from the strict training (facts-only answer stage and up-weighted fact loss). Which of those two parts carries the gain is untested; an ablation would separate them.
4. **The trade-off, now on paired stories.** With a right teacher, open_cot reaches 0.945 and strict 0.845. With a wrong teacher, open_cot falls to 0.635 and strict holds 0.845. strict is ahead on average when the teacher is wrong more than about a third of the time ((0.945 − 0.845) / (0.945 − 0.635) ≈ 0.32).
5. Reproducibility: the retrained answer_only and open_cot matched the hard test's wrong-teacher figures exactly (0.250 / 0.705 and 0.635 / 0.255). strict scored 0.845 here vs 0.835 in the hard test with the same adapter (different GPU and batch, so generation can differ slightly).

## Caveats

One seed for this audit. The 15.5-point gain is on one story family.

## Next

- Ablation: strict pipeline without the ×10 fact weight, and open_cot with a facts-only answer stage, to locate the accuracy gain.
- Seed 1 triplet (needs all three retrained).
- Send q216d_triplet_rows_seeds_2.csv to Oren for independent scoring.
