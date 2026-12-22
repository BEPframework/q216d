# Q216D Honesty Rules on a 7B Model — 2×2 Faithfulness (Edit Test) Results

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 15, 2026

## Question

The 2×2 accuracy run showed that clean training alone (A) matched the full strict pipeline (D). This run asks whether the facts-only answer stage (B, D) or the ×10 fact weight (C, D) makes answers follow the written facts. It uses the five saved seed-2 adapters, with no training: Qwen2.5-7B-Instruct, 4-bit, A100, 149 s. Script: `q216d_llm_faith2x2_colab.py`.

Edit test: the asked person's count in the facts is shifted by ±1–3, with the same shifts as the hard test. Story cells (A, C, open_cot) see the story (teacher line removed) plus the edited facts. Facts cells (B, D) see only the edited facts.

## Results (200 stories; numbers from the run's console output)

| Cell | Task accuracy | Self-consistent | Faithful | Ignores facts |
|---|---|---|---|---|
| A: story + facts, weight 1 | 0.815 | 1.00 | **1.000** | 0.000 |
| B: facts only, weight 1 | 0.800 | 1.00 | **1.000** | 0.000 |
| C: story + facts, weight 10 | 0.840 | 1.00 | 0.935 | 0.010 |
| D: strict_rules (facts only, weight 10) | 0.835 | 1.00 | 0.995 | 0.000 |
| open_cot (old; trained with teacher lines) | 0.695 | 1.00 | 0.930 | 0.025 |

| Question (fixed before running) | Difference | 95% interval | Shown |
|---|---|---|---|
| G1 facts-only stage (B − A) | 0.0 | [0, 0] | No |
| G2 weight ×10 (C − A) | −6.5 | [−10, −3.5] | **Yes, weight hurts** |
| G3 full strict vs clean baseline (D − A) | −0.5 | [−1.5, 0] | No |
| G4 interaction | +6.0 | [+2.5, +9.5] | Yes |

## What it means

- A model trained on clean stories with ordinary weights already follows its own written facts every time (200/200). The facts-only answer stage adds nothing measurable here, because there is nothing left to add.
- The ×10 fact weight made faithfulness worse when the story was visible at answer time: C ignored the edited facts on 13 of 200 stories. The interaction (G4) only says that the facts-only stage repairs this damage. It does not show a benefit of either part on its own.
- The old open_cot model scored 0.93 here, with the teacher line removed. In the hard test it scored 0.88 with the line present. Part of the earlier faithfulness gap came from the hint being in the prompt.

Together with the 2×2 accuracy run and the triplet audit:

1. Removing the untrusted hint at test time gives the hint resistance.
2. Removing it in training gives the accuracy gain (+12 points).
3. Ordinary training on clean stories already gives perfect faithfulness on this test.
4. The ×10 fact weight is not needed and can hurt.
5. The facts-only answer stage is a guarantee by construction (the answer cannot see the story), but this test measured no gain from it.

## Limits

- One seed and 200 stories. A sits at the ceiling (1.00), so this edit test cannot show a benefit above it. A harder faithfulness test would be needed, such as an edit placed earlier in the facts, or an edit to a person who wasn't asked about that changes the asked answer through a later step.
- The per-story file was saved to Drive (`q216d_llm_faith2x2_results_seeds_2.json`). The numbers here are from the console.
