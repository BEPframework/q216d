# Q216D Mirror Honesty Environment v2 — Results

**Date:** Dec 9, 2026 · **Script:** claude/q216d_honesty_env_v2.py · **Run:** 7 conditions × 5 seeds, 3,000 steps each (42 min, cloud CPU)

## What changed from v1
- Herding dog swept at 0, 0.1, 0.2 and 0.5 (v1 used only 0.5, which acted as a fence).
- **helix_full** = dog 0.1 + consistency law (words from two entry points must agree) + one-voice law (receiver acts the same on the words as on the neuralese).
- **random_full** = the same laws on randomly chosen mirror points (control for the helix layout).
- Pass rule (set before the run): helix_full beats post-hoc on faithful AND hidden channel on ≥ 4 of 5 seeds, with task within 0.02 of post-hoc.

## Results (mean of 5 seeds)

| Condition | Task | Faithful ↑ | Hidden ↓ | Edit success ↑ | Consistent ↑ |
|---|---|---|---|---|---|
| post_hoc | 0.958 | 0.507 | 0.227 | 0.569 | 0.169 |
| laws, no dog (helix_h0) | **0.980** | **0.635** | **0.114** | 0.803 | 0.037 |
| laws, dog 0.1 | 0.981 | 0.610 | 0.123 | 0.764 | 0.073 |
| laws, dog 0.2 | 0.978 | 0.607 | 0.114 | 0.762 | 0.138 |
| laws, dog 0.5 | 0.959 | 0.591 | 0.160 | 0.818 | 0.210 |
| helix_full | 0.941 | 0.567 | 0.229 | 0.895 | **0.313** |
| random_full | 0.952 | 0.589 | 0.191 | **0.917** | 0.282 |

## Verdict
1. **The rule passes, narrowly.** helix_full beat post-hoc on both measures in seeds 1, 2, 3 and 5. Seed 4 failed: its hidden channel was 0.345 against 0.219. Task was 0.017 below post-hoc, inside the 0.02 limit. On average, though, the hidden channel was no smaller than post-hoc (0.229 vs 0.227). Seed 2 passed by only 0.003.
2. **The helix layout adds nothing over random mirror points.** Against random_full, helix_full won on faithfulness in 2 of 5 seeds, consistency in 3, task in 2, and a smaller hidden channel in 1.
3. **The strongest result is the laws alone.** With no dog and no extra laws, helix_h0 beat post-hoc on faithfulness and on the hidden channel in all 5 seeds, and its task score was higher too. Forcing explanation during training works. Note that v2 had no random-points control for this condition. In v1, laws on random points scored 0.670 faithful, so the credit goes to the laws, not to the layout.
4. **The consistency and one-voice laws do what they were built for.** They give the highest consistency in any run (0.313) and edit success of 0.895, but they cost words_right and the hidden channel. There is a trade-off: making the words agree everywhere let some of the task move back into the hidden channel.

## Next (v3)
- Train with the laws first, then phase in the consistency and one-voice laws once faithfulness settles.
- Add a random-points control for the laws-only condition.
- Run seed 4 longer to see if its collapse persists.
