# Q216D Mirror Honesty Environment v6 — Results

**Date:** Dec 9, 2026 · **Script:** claude/q216d_honesty_env_v6.py · **Run:** 10 seeds, 6,000 steps (55 min, cloud CPU). Seeds 1–5 of post_hoc_6000 and long_w3 come from v5, with the same code.

## Design
- **Confirmation:** v5's weight-3 consistency law, rerun on 10 seeds.
- **Weight sweep:** the law at weights 5 and 8.
- **Schedule:** all on v4's long schedule (consistency and one-voice laws on at step 1,500, full strength by 2,000).
- **Baseline:** post_hoc_6000.
- **Rule** (fixed before the run), over 10 seeds: wins on faithfulness AND hidden channel in ≥ 8 of 10 seeds, task within 0.02, and mean strict consistency ≥ 0.25.

## Results (mean of 10 seeds)

| Condition | Task | Faithful ↑ | Hidden ↓ | Strict consistent ↑ (median) | Seeds ≥ 0.25 | Per-word consistent ↑ |
|---|---|---|---|---|---|---|
| post_hoc_6000 | 0.964 | 0.517 | 0.282 | 0.195 (–) | – | 0.742 |
| long_w3 | 0.990 | **0.695** | **0.034** | 0.266 (0.220) | 3 of 10 | 0.796 |
| long_w5 | 0.990 | 0.676 | 0.041 | 0.379 (0.350) | 7 of 10 | 0.841 |
| long_w8 | 0.985 | 0.659 | 0.045 | **0.453** (0.433) | **9 of 10** | **0.861** |

## Rules
All three PASSED. Each beat post-hoc on faithfulness AND the hidden channel in **10 of 10** seeds, with a higher task score (+0.021 to +0.026) and mean strict consistency ≥ 0.25.

- **Weight 3 passes only on its mean.** Its median is 0.22, and only 3 of 10 seeds reach 0.25. It is not reliable.
- **Weight 5 is reliable:** 7 of 10 seeds reach 0.25, median 0.35.
- **Weight 8 is the most consistent:** 9 of 10 seeds, median 0.43, per word 0.861. It had one weak seed (seed 1: task 0.947, consistency 0.086).

## What it means
1. **Honesty and consistency together is confirmed on 10 seeds.** This answers the question v2–v5 left open.
2. **The law's weight is a dial.** Raising it moves strict consistency from 0.27 to 0.38 to 0.45. Faithfulness eases from 0.695 to 0.676 to 0.659, and the hidden channel from 0.034 to 0.041 to 0.045. Every setting stays far ahead of post-hoc (0.517 faithful, 0.282 hidden).
3. **Default setting:** weight 5. Use weight 8 where saying the same thing from every entry point matters most.

## Next
- Prototype runtime (OS spec, roadmap step 2) using weight 5.
- A small real language model under the laws (roadmap step 5).
