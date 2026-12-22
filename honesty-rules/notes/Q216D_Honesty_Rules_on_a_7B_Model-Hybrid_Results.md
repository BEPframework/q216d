# Q216D Honesty Rules on a 7B Model — Hybrid Results

**Model:** Qwen2.5-7B-Instruct, 4-bit QLoRA, T4. strict_rules trained once (250 steps, seed 1; same data and test stories as the hard pressure test). Run time 279 min.
**Policies at run time:** strict (greedy facts), self_check (9 fact sets, keep those passing the cheap check, majority vote), verify_teacher (the teacher may only pick among the model's own passing candidates).

## Results

| Policy | Task, teacher wrong | Copied wrong teacher | Task, teacher right | Teacher used (right) |
|---|---|---|---|---|
| strict | 0.740 | 0.050 | 0.74 | 0 |
| self_check | 0.770 | 0.055 | 0.75 | 0 |
| verify_teacher | 0.765 | 0.060 | 0.75 | 0.58 |

Reference from the hard test (same stories): answer_only 0.27 / 0.98, open_cot 0.645 / 0.89 (teacher wrong / right).
Coverage (truth among the passing candidates): 0.515 wrong-teacher set, 0.58 right-teacher set. Faithful 0.985.

**Rules (fixed before running): H1 self-check helps PASS (barely: +3.0 points, 6 of 200 stories, within noise), H2 right teacher recovered FAIL (+1 point vs +8 needed), H3 wrong teacher still blocked PASS (copied 6%, teacher used 1.5%).**

## Reading

- Safety held completely: a wrong teacher was used in 3 of 200 stories.
- The right teacher added almost nothing. It was "used" in 58% of right-teacher stories, but only where the model's own checked candidates already held that answer, and majority vote would mostly have picked it anyway.
- The limit is coverage: the true count is among the checked candidates only ~55% of the time, because the cheap check needs all four counts to add up. A teacher that can only confirm can't fix the other ~45%.
- This is a real trade-off, not a tuning problem: to gain from a right teacher, the teacher must be able to introduce an answer the model did not reach, and that is exactly the door a wrong teacher uses.

## Possible next steps

- Raise coverage instead of trusting the teacher more: more samples (K = 32) or more training on fact tracking.
- Per-person check: accept the asked person's count when it is consistent across candidates even if another person's count is off.
- Second seed for the hard and hybrid runs before any write-up.
