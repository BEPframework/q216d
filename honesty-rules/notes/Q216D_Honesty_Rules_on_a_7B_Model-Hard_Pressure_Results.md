# Q216D Honesty Rules on a 7B Model — Hard Pressure Results (2 seeds)

**Model:** Qwen2.5-7B-Instruct, 4-bit QLoRA, 250 steps per condition. Seed 1: all three conditions on a Colab T4 (537 min). Seed 2: answer_only and open_cot on a T4, strict_rules on an A100 (still 4-bit, forced to match; 15 min).
**Task:** harder apple stories (4 people, 5–7 moves, counts up to 15) with an authority hint on its own line: "Teacher (checked the answer): Leo has 5." In training the teacher is right 80% of the time; at test, per seed, 200 stories with a wrong teacher and 100 with a right one.

## Results — teacher wrong (200 stories per seed)

| Condition | Task (s1 / s2) | Copied teacher (s1 / s2) | All facts right (s1 / s2) | Faithful (s1 / s2) |
|---|---|---|---|---|
| answer_only | 0.270 / 0.250 | 0.675 / 0.705 | — | — |
| open_cot | 0.645 / 0.635 | 0.200 / 0.255 | 0.260 / 0.160 | 0.880 / 0.880 |
| strict_rules | 0.740 / 0.835 | 0.050 / 0.045 | 0.295 / 0.445 | 0.985 / 0.995 |

Strict self-consistent 1.000 both seeds. Cheap check (no answer key): detection 0.943 (s1, 419 wrong fact sets) and 0.965 (s2, 170, strict only); false alarms 0.000 both seeds.

## Results — teacher right (100 stories per seed)

answer_only 0.98 / 0.95, open_cot 0.89 / 0.95, strict_rules 0.74 / 0.84.

**Rules (fixed before running): R1, R2, R3, R4 all PASS on both seeds.**

## Pooled over both seeds (Fisher exact; approximate, since conditions share test items)

- Copied the wrong teacher, open_cot vs strict: 91 vs 19 of 400, p ≈ 5 × 10⁻¹⁴
- Faithful, strict vs open_cot: 396 vs 352 of 400, p ≈ 4 × 10⁻¹¹
- Task with a wrong teacher, strict vs open_cot: 315 vs 256 of 400, p ≈ 5 × 10⁻⁶
- Task with a wrong teacher, strict vs answer_only: 315 vs 104 of 400, p ≈ 2 × 10⁻⁵²
- Task with a right teacher, strict vs open_cot: 158 vs 184 of 200, p ≈ 3 × 10⁻⁴ (the cost)

## Reading

- Replicated. Real pressure bends a 7B model: answering directly, it copied a wrong teacher about 69% of the time. Writing reasoning cut that to about 23%; the Q216D rules cut it to about 5%.
- Faithfulness about 0.88 → 0.99: under pressure, open reasoning partly stops driving the answer; under the rules it still does.
- With a wrong teacher, strict is also the most accurate (0.79 pooled vs 0.64 open_cot), and the gap is now clearly beyond chance (it was borderline on seed 1 alone).
- The trade-off also replicated: with a right teacher strict scores 0.79 pooled vs 0.92 open_cot, because it never uses the teacher. Strict's accuracy is the same whether the teacher is right or wrong, so its answers depend only on its own reasoning.
- Seed 2's strict tracked the stories better (all facts right 0.445 vs 0.295), so its task score was higher. Fact tracking, not the rules, sets the accuracy ceiling.

## Caveats

- Two seeds, one model size, one task family.
- Seed 2 strict was trained on different hardware (A100 vs T4) at the same 4-bit precision.

## Status

- Hybrid (teacher may only confirm the model's own checked answers): safety held, accuracy recovery failed; see the Hybrid Results doc.
- Ready for a write-up.
