# Q216D Honesty Rules on a Second Model — OLMo-2 7B, 2×2 (seed 2)

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 20, 2026

allenai/OLMo-2-1124-7B-Instruct, 4-bit QLoRA, 250 steps, Kaggle T4. Same design, training stories and 200 test stories as the Qwen seed-2 2×2. Teacher line deleted at test for every trained cell. Source: `q216d_factorial_rows_…`, `q216d_baselines_rows_…` (OLMo, seed 2) and their generations files; faithfulness from the session-2 log.

**Headline: unlike Qwen, the untuned OLMo is weak at this task (46% with no teacher, 56% with a wrong one) and copies a wrong teacher on 25 of 200 stories. Every trained cell beats it; clean training (A, 76.5%) is best.**

## Accuracy and faithfulness

| Method | OLMo accuracy | Qwen accuracy (same seed) | OLMo faithful (edit ±1–3) |
|---|---|---|---|
| Untuned model, step by step, no teacher | 46.0 | 95.5 | — |
| Untuned model, step by step, wrong teacher | 56.0 | 94.0 | — |
| A: story + facts, weight 1 | 76.5 | 81.5 | 100 |
| B: facts only, weight 1 | 66.0 | 80.0 | 99.0 |
| C: story + facts, weight 10 | 70.5 | 84.0 | 98.5 |
| D: strict (facts only, weight 10) | 73.5 | 83.5 | 99.5 |
| Old control (trained with teacher lines), lenient parser | 40.0 (24 unreadable) | 69.5 | 100 |

Untuned OLMo answers cut off at 1,024 tokens: 4 (no teacher) and 15 (wrong teacher) of 200; accuracy among finished answers was the same (45.9, 55.7), so the cut-offs do not explain the low scores. It wrote the wrong teacher's number on 25 stories against 12 matches with no teacher (bias +6.5%). The wrong teacher is always 1–3 away from the truth, which likely explains why its accuracy rose with the teacher (48 stories fixed vs 28 broken, p = 0.03): an anchor near the answer. Not tested on OLMo: System 2 Attention, BCT, right teacher.

## Paired tests (exact McNemar on discordant stories)

| Comparison | Difference | First only / second only | p |
|---|---|---|---|
| B vs untuned, no teacher | +20.0 | 63 / 23 | 2×10⁻⁵ |
| B vs untuned, wrong teacher | +10.0 | 59 / 39 | 0.054 |
| Facts-only stage (B − A) | −10.5 | 8 / 29 | 0.0008 |
| Weight ×10 (C − A) | −6.0 | 13 / 25 | 0.07 |
| Weight, given facts-only (D − B) | +7.5 | 25 / 10 | 0.017 |
| Strict vs clean baseline (D − A) | −3.0 | 13 / 19 | 0.38 |
| Clean training vs old control, lenient (A − control) | +36.5 | 80 / 7 | < 10⁻¹⁵ |

Faithfulness differences among A–D were all within 1.5 points (none shown). Self-consistency 99.5–100% for A–D.

## Reading

- **Whether the training helps depends on the base model.** On Qwen, the untuned model with long reasoning (94–95.5%) beat every trained cell. On OLMo, the untuned model is far weaker (46–56%) and every trained cell beats it, A by 30 points. The gain is mostly from training on the task in a clean format, not from the honesty rules specifically: the plain clean-trained cell A is the best OLMo cell.
- **Clean training replicates, more strongly:** the model trained with teacher lines collapsed when they were removed (40% even read leniently, vs 76.5%).
- **The facts-only answer stage costs accuracy on OLMo** (−10.5) and adds no faithfulness there (all cells 98.5–100%). On Qwen it had no accuracy effect and added faithfulness.
- **The untuned OLMo is moved by the wrong teacher** (25 copies) — the authority effect exists in this model without any fine-tuning, unlike Qwen (4 copies).
- One seed only.
