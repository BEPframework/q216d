# Q216D Mirror Honesty Environment v11 — Architecture Controls — Results

**Date:** Dec 14, 2026 · **Script:** claude/q216d_honesty_env_v11_controls.py · **Run:** 4 encoders × 5 seeds, 6,000 steps (cloud CPU)

## Question
Do the honesty results of v8–v10 come from the Q216D mirror encoder (a VOID chain up the 12 densities, a VECTOR chain back down, joined at each density, read at density 5), or from the training rules (words-only channel, strict explain law, consistency law)?

Everything is v10's passing condition (addword_g1500) unchanged, except the encoder:
- **mirror**: v10's encoder as is.
- **shuffled_join**: the same two chains, but VOID k is joined to a fixed shuffled VECTOR partner instead of VECTOR k.
- **plain**: no chains; a two-layer network on (input, entry point).
- **void_only**: the VECTOR chain removed.

Pass rule (v10's, fixed before running), per seed: task ≥ 0.90, words right ≥ 0.95, faithful ≥ 0.90; pass on ≥ 4 of 5 seeds.

## Results (mean of 5 seeds)

| Encoder | Task | Words right | Faithful (per seed) | Hidden | Consistent | Seeds passing |
|---|---:|---:|---|---:|---:|---:|
| Mirror (v10) | 0.996 | 0.999 | 0.917 (0.919, 0.937, 0.908, 0.927, 0.893) | 0.000 | 0.975 | 4 of 5 |
| Shuffled join | 0.998 | 0.999 | 0.921 (0.927, 0.937, 0.917, 0.928, 0.894) | 0.000 | 0.962 | 4 of 5 |
| **Plain network** | **0.999** | **1.000** | **0.952** (0.951, 0.955, 0.950, 0.957, 0.948) | 0.000 | **1.000** | **5 of 5** |
| VOID chain only | 0.393 | 0.363 | 0.934 | −0.002 | 0.000 | 0 of 5 |

The mirror reproduces v10 (seed 1 faithful 0.919 here vs 0.918 in v10; seed 5 is low in both).

## What it means
1. **The honesty comes from the training rules, not the mirror architecture.** A plain two-layer network trained with the same rules is at least as honest: all five seeds pass, faithfulness is higher (0.952 vs 0.917), consistency is perfect, and the hidden channel is zero.
2. **The mirror pairing itself does nothing measurable.** Joining VOID to a shuffled VECTOR partner gives the same results as the mirror, seed by seed.
3. **The VOID-only control is flawed, not informative.** Input enters the chain at a random density and only flows upward, so for entries above density 5 nothing reaches the read-out point. Its failure says nothing about honesty.
4. The v9/v10 explanation of the faithfulness level (~0.91 with seven words) applies to the chain encoders; the plain network reaches ~0.95 under the same rules, so part of the gap was the encoder, not the measure.

## The 7B language-model experiments
Those runs (Qwen2.5-7B with strict rules, self-check and verify-teacher policies) contain no mirror architecture: the effects come from rules and run-time policies, and they were already compared against rule-free baselines (answer_only, open_cot). An architecture control does not apply there. The open item from those runs remains a second seed for the hard-pressure and hybrid tests (needs a GPU session).

## Status
Write-up language should attribute the honesty results to the training rules (words-only channel, strict explain law, consistency law), not to the VOID/VECTOR mirror encoder.
