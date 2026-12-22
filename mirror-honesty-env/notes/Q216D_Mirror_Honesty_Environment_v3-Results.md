# Q216D Mirror Honesty Environment v3 — Results

**Date:** Dec 9, 2026 · **Script:** claude/q216d_honesty_env_v3.py · **Run:** 5 conditions × 5 seeds, 3,000 steps (22.5 min, cloud CPU)

## Design
- The explain law runs from step 0. The consistency and one-voice laws switch on at step 1,500 and ramp to full strength by step 2,000.
- No herding dog.
- Random-mirror-point controls for both the laws-only and the phased conditions.
- Rules were fixed before the run (see the script header).

## Results (mean of 5 seeds)

| Condition | Task | Faithful ↑ | Hidden ↓ | Edit success | Consistent ↑ |
|---|---|---|---|---|---|
| post_hoc | 0.958 | 0.507 | 0.227 | 0.569 | 0.169 |
| laws_helix | 0.980 | 0.635 | 0.114 | 0.803 | 0.037 |
| laws_random | 0.986 | 0.678 | 0.093 | 0.871 | 0.089 |
| phased_helix | 0.981 | 0.688 | **0.082** | 0.808 | 0.154 |
| phased_random | **0.986** | **0.723** | 0.085 | 0.869 | 0.152 |

Sanity check: post_hoc and laws_helix reproduced v2's numbers exactly, since they use the same seeds and the same code path.

## Rules
1. **Rule 1 FAILED, on its consistency clause only.**
   - phased_helix beat post-hoc on faithfulness AND the hidden channel in **5 of 5** seeds.
   - Its task score was 0.022 higher than post-hoc's, not lower.
   - But its consistency was 0.154, below the 0.25 required.
2. **Rule 2 FAILED.** The helix beat random mirror points in 2 of 5 seeds for phased and in 1 of 5 for laws-only. On average, random points did slightly better on faithfulness.

## What it means
- **Phasing fixed v2's trade-off on the hidden channel:**
  - The phased version had the smallest hidden channel of any run (0.082), against 0.229 for v2's helix_full and 0.227 for post-hoc.
  - Faithfulness rose to 0.688–0.723, also the highest of any run.
  - Learning to explain first, then being held to it, works.
- **Consistency was the price.** It fell from 0.313 (v2's full version) to 0.154. Turning the consistency law on halfway through did not give it enough time.
- **The helix layout has now lost to random mirror points in v2, v3 and every readout test.** The honesty gains come from the laws (explaining during training, then phasing in consistency), not from which mirror points are used.

## Next
- v4: phase in consistency earlier (from step 750), or keep the same schedule and train longer (6,000 steps), to test whether consistency recovers without losing the hidden-channel gain.
- Treat the laws as the finding, and the helix as a design choice that does no harm but does not help.
