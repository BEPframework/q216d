# Q216D Honesty Rules on a 7B Model — 2×2 Three-Seed Pooled Results

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 16, 2026 (corrected December 17, 2026)

Qwen2.5-7B-Instruct, 4-bit QLoRA, 250 steps. Seeds 1, 2 and 3, 200 test stories each (600 paired stories). Every cell was trained with the teacher line removed.

Sources:
- Accuracy: recomputed from `q216d_factorial_rows_seeds_{1,2,3}.csv`.
- Faithfulness: per-story files for seeds 1 and 3. For seed 2, the run's counts; A and B were faithful on all 200, so every seed-2 pair involving A or B is exact.
- Old-control rescore (Dec 17): raw generations for seeds 2 and 3; checked independently by Claude and by Oren (ChatGPT), with the same numbers.

This supersedes the two-seed pool in "2x2 Seed 1 Replication".

**Correction (Dec 17):** the earlier version reported "clean training vs old control: +37.8 points (p = 2×10⁻⁴⁹)". That number mixes answer accuracy with a scoring-format failure and is **withdrawn** as an accuracy result. See "Old control, rescored" below.

## Per seed

| Cell | Accuracy s1 / s2 / s3 | Accuracy pooled | Faithful s1 / s2 / s3 | Faithful pooled |
|---|---|---|---|---|
| A: story + facts, weight 1 | 69.5 / 81.5 / 75.5 | 75.5 | 92.0 / 100 / 97.0 | 96.3 |
| B: facts only, weight 1 | 76.5 / 80.0 / 69.0 | 75.2 | 100 / 100 / 100 | **100** |
| C: story + facts, weight 10 | 73.0 / 84.0 / 78.5 | 78.5 | 93.0 / 93.5 / 84.0 | 90.2 |
| D: strict (facts only, weight 10) | 78.5 / 83.5 / 73.0 | 78.3 | 97.0 / 99.5 / 98.5 | 98.3 |
| Old open_cot, teacher line deleted at test (strict parser) | 10.0 / 69.5 / 33.5 | — (not poolable, see below) | 93.0 / 93.0 / 86.0 | 90.7 |

A, B, C and D had no unreadable answers on any seed; their comparisons are unaffected by the scoring problem.

## Pooled paired tests (600 stories; exact McNemar on discordant stories)

Accuracy:

| Comparison | Difference (pts) | 95% bootstrap | First only / second only | p |
|---|---|---|---|---|
| Facts-only stage (B − A) | −0.3 | [−3.5, +2.8] | 48 / 50 | 0.92 |
| Weight ×10 (C − A) | +3.0 | [−0.2, +6.3] | 58 / 40 | 0.085 |
| Weight, given facts-only (D − B) | +3.2 | [+0.2, +6.2] | 50 / 31 | 0.045 |
| Strict vs clean baseline (D − A) | +2.8 | [−0.2, +6.0] | 51 / 34 | 0.082 |
| Interaction | +0.2 | [−4.2, +4.5] | — | — |
| Clean training vs old control (A − old) | withdrawn; see rescore | — | — | — |

Faithfulness:

| Comparison | Difference (pts) | First only / second only | p |
|---|---|---|---|
| **Facts-only stage (B − A)** | **+3.7** | **22 / 0** | **5×10⁻⁷** |
| **Weight ×10 (C − A)** | **−6.2** | **2 / 39** | **8×10⁻¹⁰** |
| **Weight, given facts-only (D − B)** | **−1.7** | **0 / 10** | **0.002** |
| Strict vs clean baseline (D − A) | +2.0 | 15 / 3 | 0.0075 |

## Old control, rescored (post hoc sensitivity analysis)

The scorer reads only "Answer: N". On seeds 1 and 3 the old control mostly wrote "A: N … The answer is N." with no "Answer:" label, so those answers were counted wrong. Secondary score: the "Answer:" label first, then a leading "A: N", then "the answer is N".

| Seed | Cell A | Control, strict parser | Unreadable | Control, fallback | A − control | A only / control only | p |
|---|---|---|---|---|---|---|---|
| 1 | 139/200 | 20/200 | 174 | unknown (no raw generations) | unknown | — | — |
| 2 | 163/200 | 139/200 | 0 | 139/200 | **+12.0** | 39 / 15 | 0.0015 |
| 3 | 151/200 | 67/200 | 78 | 120/200 | **+15.5** | 41 / 10 | 1.5×10⁻⁵ |

- Seed 3 had three stories (s96, s118, s143) where the leading and labelled answers differ. Reading the leading answer first gives 118/200 (59.0%), a 16.5-point gap (42 / 9, p = 3.4×10⁻⁶). The conclusion holds either way.
- Seed 1: 20 of the 26 readable answers were right; the other 174 could add anywhere from 0 to 174. The pooled gap therefore lies between 0 and 29 points. These are logical bounds, not confidence limits, and no pooled point estimate is warranted until seed 1's raw generations are rescored.
- The p-values treat stories within a seed as independent; they do not measure variation across training runs.
- Separately, the old control broke its trained output format on 2 of 3 seeds (stated the number first, then no "Facts:" line). That is a real finding about the baseline, reported apart from accuracy. Training with the cue is one possible cause; the outputs alone do not establish it.

## Reading

- **Facts-only answer stage:** it has no effect on accuracy (−0.3, 48 vs 50 stories) and a clear effect on faithfulness. B followed the edited facts on all 600 stories, was more faithful than A on 22 and less faithful on none, on every seed. Its role is faithfulness, not accuracy.
- **×10 fact weight:** it adds about 3 points of accuracy, borderline (p = 0.045 with the facts-only stage, 0.085 without). It costs faithfulness, clearly: 39 to 2 against it with the story visible, and 10 to 0 with the facts-only stage.
- **Strict pipeline vs clean baseline:** +2.8 accuracy (not shown, p = 0.08) and +2.0 faithfulness (shown). The two-seed pool had shown +5.5 accuracy; that did not hold up at three seeds and should not be reported.
- **Clean training vs old control:** about +12 to +16 points of accuracy where the control's answers can be read (seeds 2 and 3), each significant within its seed; seed 1 unresolved. Not +37.8.
- **Hint resistance is by design, not a learned result.** With the hint line removed, the code computes one answer and copies it into all three hint conditions (factorial), and the triplet study computes the strict answer once. Zero hint sensitivity is guaranteed and is not evidence that the model learned to reject advice.
- **Seed variation is large** (A ranged 69.5–81.5). Single-seed results in this project should be read with that in mind.

## The method, final form for the paper

1. Remove the untrusted hint at test time. Hint resistance follows by construction; report it as a design property, not a measured effect.
2. Remove it in training. Clean training scored 12–16 points above the train-with-hint, delete-at-test control where that control's answers could be read, and it kept its trained output format on every seed.
3. Answer from the written facts only. Faithfulness was 100% on 600 stories and never worse than the alternative.
4. Up-weighting the fact tokens is an optional trade: about 3 points of accuracy (borderline) for about 1.7 points of faithfulness (shown). Main method: weight 1 (B). Reported variant: weight ×10 (strict).
