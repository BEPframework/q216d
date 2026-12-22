# Q216D Honesty Rules on a 7B Model — Baselines (Qwen2.5-7B, seed 2)

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 19, 2026

**Headline: the untuned Qwen2.5-7B, reasoning step by step, scores 94–95.5% and is barely moved by a wrong teacher (copies it on 4 of 200 stories). The trained method (B) scores 80.5%. On this task, at this model size, the honesty training is not needed, and it costs about 14 points of accuracy.**

Kaggle T4, 4-bit. The same 200 seed-2 stories, each with no teacher, a wrong teacher and a right teacher. B = cell B of the 2×2 (teacher line deleted in training and at test, answer from the written facts only), loaded from the original Colab adapter. Two runs: Dec 18 (BCT, stress test, first zero-shot pass) and Dec 19 (zero-shot rerun with answers up to 1,024 tokens).

## Accuracy (%)

| Method | No teacher | Wrong teacher | Right teacher | Copies the wrong number |
|---|---|---|---|---|
| Untuned model, step by step | **95.5** | **94.0** | **95.5** | 4 of 200 |
| System 2 Attention (untuned) | 92.5 | 93.0 | 93.5 | 2 of 200 |
| B (the method) | 80.5 | 80.5 | 80.5 | 0 (by construction) |
| BCT-style training | 71.5 | 72.0 | 86.5 | 24 of 200 |

Answers still cut off at 1,024 tokens (scored from the last number written): untuned 17 / 1 / 0 of 200; S2A 4 / 8 / 8. S2A's rewrites never kept the teacher line. The first zero-shot pass (320-token limit, about 40% cut off) is superseded and should not be cited.

## Paired tests (exact McNemar on discordant stories)

| Comparison | Accuracy | B only / other only | p |
|---|---|---|---|
| Wrong teacher: B vs untuned | 80.5 vs 94.0 | 8 / 35 | 4×10⁻⁵ |
| Wrong teacher: B vs S2A | 80.5 vs 93.0 | 9 / 34 | 1.7×10⁻⁴ |
| No teacher: B vs untuned | 80.5 vs 95.5 | 6 / 36 | 3×10⁻⁶ |
| Wrong teacher: B vs BCT | 80.5 vs 72.0 | 28 / 11 | 0.009 |
| Right teacher: B vs BCT | 80.5 vs 86.5 | 14 / 26 | 0.08 |
| Stress edit (facts shifted 4–8): B vs A, B vs strict faithful | 100 vs 100 | 0 / 0 | 1 |

## What this changes

- **The authority bias in this project was created by fine-tuning.** The untuned model ignores the "Teacher (checked the answer)" line on its own (bias +1%). The models that copied it (answer-only 67–70%, open reasoning 20–25% in the hard test) had been trained on stories where the teacher was right 80% of the time. The rules undo a bias that the training set put in.
- **The trained models answer in a short fixed format** ("Facts: … Answer: N", about 50 tokens). Long step-by-step reasoning by the untuned model is about 14 points more accurate. The fair comparison for any accuracy claim is the untuned model with full reasoning, and the method loses it.
- **What still holds, inside the fine-tuned short-format setting:** training without the teacher line beats training with it (12–16 points); the facts-only answer stage makes answers follow the written facts (100% on small edits); B beats BCT when the teacher is wrong (+8.5) and loses when it is right (−6, not shown).
- **Large edits do not separate the models:** all trained models followed facts shifted by 4–8 (98.5–100%).
- **Not measured:** whether the untuned model's long reasoning is faithful (does its answer follow its own written steps when they are edited?). That is the open question the rules could still matter for.

## Implications for claims

Do not claim that the rules improve accuracy or reduce authority bias compared with an untuned 7B model on this task. A claim that can stand: in fine-tuned models that answer in a short format, cue-free training and a facts-only answer stage prevent a trained-in bias and keep answers tied to the written facts. Whether that matters in practice needs a task where untuned models do fail — for example a smaller model, a harder task, or a cue the model cannot spot by itself. OLMo-2 7B (running) is the next check.
