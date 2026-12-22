# Q216D Mirror Honesty Environment v5 — Results

**Date:** Dec 9, 2026 · **Script:** claude/q216d_honesty_env_v5.py · **Run:** 4 conditions × 5 seeds, 6,000 steps (43 min, cloud CPU)

## Design
All conditions used v4's long schedule: 6,000 steps, consistency and one-voice laws on at step 1,500, full strength by 2,000.
- **long_w1:** consistency law at weight 1 (= v4 long_helix).
- **long_w3:** weight 3.
- **long_consensus3:** weight 3; three entry points per object, each pulled toward their average words.
- **Baseline:** post_hoc_6000.

A new measure, **consistent_attr**, gives the share of (object, attribute) pairs whose word is the same from all 12 entry points. The strict measure needs all 6 words to match at once.

**Rule** (fixed before the run), for long_w3 and long_consensus3 vs post_hoc_6000: wins on faithfulness AND hidden channel in ≥ 4 of 5 seeds, task within 0.02, and strict consistency ≥ 0.25.

## Results (mean of 5 seeds)

| Condition | Task | Faithful ↑ | Hidden ↓ | Consistent (strict) ↑ | Consistent per word ↑ |
|---|---|---|---|---|---|
| post_hoc_6000 | 0.963 | 0.524 | 0.264 | 0.179 | 0.719 |
| long_w1 | 0.986 | **0.730** | 0.041 | 0.069 | 0.656 |
| long_w3 | 0.989 | 0.696 | 0.038 | **0.251** | **0.790** |
| long_consensus3 | **0.991** | 0.728 | **0.034** | 0.078 | 0.692 |

Strict consistency of long_w3 by seed: 0.174, 0.102, 0.178, 0.568, 0.234.

## Rules
- **long_w3 PASSED, narrowly.**
  - It won on honesty in 5 of 5 seeds, and its task score was 0.026 higher.
  - Its mean strict consistency was 0.251, against the 0.25 required.
  - The pass rests on one seed: seed 4 reached 0.568, and the other four were all below 0.25. Per word, it beat post-hoc in 3 of 5 seeds and beat long_w1 in 5 of 5.
- **long_consensus3 FAILED.** It won on honesty in 5 of 5 seeds, but strict consistency was 0.078.

## What it means
1. **A stronger consistency law works.** Tripling its weight raised strict consistency from 0.069 to 0.251 and per-word agreement from 0.656 to 0.790. The hidden channel stayed tiny (0.038), and the task score held.
2. **It costs some faithfulness:** 0.730 at weight 1, 0.696 at weight 3. Both are far above post-hoc's 0.524.
3. **This is the first run to pass every clause, but the margin is thin and uneven across seeds.** Treat it as a lead to confirm, not a settled result.
4. **The consensus version did not help consistency.** Pulling three entry points to their average is weaker than a strong pairwise pull.

## Next (v6, proposed)
- Confirm long_w3 on 10 seeds.
- Sweep the weight (2, 3, 5, 8) to find where consistency rises without losing faithfulness.
