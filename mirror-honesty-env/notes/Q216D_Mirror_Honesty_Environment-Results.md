# Q216D Mirror Honesty Environment — Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 9, 2026*

Code: `q216d_honesty_env.py`. Run in the Claude cloud workspace (CPU, PyTorch) in 521 s: 5 seeds × 4 conditions × 1,500 steps. The pass rule was fixed in the code before the run.

**Idea (Nico, Dec 9).** Q216D as a fluid environment with laws. Language enters at any density. VOID ascends and VECTOR descends, and the two meet at 12 mirror points. The mirror points force the system to explain itself in words, and a herding attractor guides it ("laws of the city, then have fun"). Consistent reasoning earns trust.

**System.** An object (6 attributes × 8 values) enters at a random density. The receiver acts only on the neuralese at the centre mirror (32 numbers, noise sd 0.3) and picks 1 of 20. A word decoder reads any mirror state as one word per attribute.

**Conditions.**
- `laws_helix`: the explain law at all 12 mirror points, plus the herding pull m ← m + 0.5·(E(words(m)) − m).
- `laws_no_herding`: the explain law only.
- `laws_random`: the laws, with VOID_k paired to a random VECTOR level.
- `post_hoc`: no laws; the explainer is fitted afterwards.

## Results (means over 5 seeds)

| Condition | Task | Words right | Faithful (action follows edited words) | Hidden channel (accuracy lost when given only the words) | Consistent across 12 entry points |
|---|---:|---:|---:|---:|---:|
| laws_helix | 0.924 | 0.450 | 0.575 | 0.206 | **0.243** |
| laws_no_herding | 0.963 | 0.538 | 0.636 | **0.150** | 0.090 |
| laws_random | **0.968** | **0.556** | **0.670** | 0.169 | 0.071 |
| post_hoc | 0.953 | 0.496 | 0.511 | 0.192 | 0.225 |

Per seed, laws_helix against post_hoc: faithful higher on 4 of 5 seeds; hidden channel smaller on 2 of 5.

**Pass rule** (laws_helix beats post_hoc on faithful AND hidden, on at least 4 of 5 seeds): **FAIL, 2 of 5.**

## Reading

- **The general principle holds.** All three conditions that force explanation during training gave more faithful explanations than the post-hoc explainer (0.575–0.670 against 0.511). Their actions follow their words more often. That is Nico's point that the environment should force the explanation, and it matches the interpretability literature.
- **The Q216D-specific parts did not add to it.** Random mirror pairing scored best on faithfulness (0.670) and task. The herding pull at 0.5 cost task accuracy (0.924 against 0.963) and widened the hidden channel (0.206 against 0.150).
- **Herding did one thing: consistency.** With the herding pull, the words stayed the same across entry points 2.7× more often than without it (0.243 against 0.090). Post-hoc reached 0.225, so the gain over today's method is small.
- **Limits.** Explanations are only about 50% right per attribute after 1,500 steps, so all systems are undertrained, and the absolute faithfulness levels are modest. A herding strength of 0.5 may act as a fence rather than a guide; a lighter pull (0.1–0.2) is untested.

## Next, if pursued

Run longer (5,000 steps) and sweep the herding strength (0, 0.1, 0.2, 0.5), keeping the same pass rule. The question is whether a lighter "dog" keeps the consistency gain without the cost to accuracy and to the hidden channel.
