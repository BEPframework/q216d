# Q216D Neuralese Communication Test — Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 8, 2026*

Code: `q216d_neuralese_comm.py`. Run in the Claude cloud workspace (CPU, PyTorch) in 656 s: 5 seeds × 6 channels × 4,000 training steps. Replicated by Nico on Google Colab (T4). Dim-5, plain and grouped scores matched to 3 decimals. Trit scores differed by up to 0.02 per seed, because hard thresholds flip on tiny GPU-vs-CPU rounding differences. Every comparison came out the same on both machines. The pass rule was fixed before running.

**Game.** Objects have 6 attributes × 8 values (262,144 objects), and 20% of combinations are never seen in training. Sender A sees attributes 1–3, and sender B sees attributes 4–6. They can only write vectors. A receiver sees only the channel and must pick the right object out of 20. Gaussian noise with sd 0.5 is added to continuous channels. "Readable" means that a linear probe trained on training messages reads each attribute from held-out messages (chance 0.125).

## Results (means over 5 seeds, cloud run)

| Channel | Receiver sees | Held-out accuracy | Readable |
|---|---|---:|---:|
| Q216D dim 5 | 24 pressure sums (APP, VEP per density) | 0.951 | 0.563 |
| Plain, 24 numbers | 24 values written directly | 0.957 | 0.651 |
| Random groupings, 24 | the same sums over random groups of 8 thruster values | 0.821 | 0.518 |
| Q216D trit | 12 observer trits | 0.954 | 0.463 |
| Plain symbols, 12 × 4 | 12 four-state symbols | 0.996 | 0.632 |
| Full Rocket | all 192 values | 0.999 | 0.998 |

Training accuracy was within 0.005 of held-out accuracy for every channel, so generalising to unseen combinations was not the limit anywhere.

## Pass rule (beat the channel's control(s) on held-out accuracy on at least 4 of 5 seeds)

| Comparison | Seeds won | |
|---|---:|---|
| Dim 5 vs random groupings | 5 of 5 | won, by 0.13 on average |
| Dim 5 vs plain 24 | 1 of 5 | lost, by 0.006 on average |
| Trit vs plain symbols | 0 of 5 | lost, by 0.04 on average |

**Dim 5: FAIL overall.** It beats random groupings but not the plain channel. **Trit: FAIL.**

## Reading

- Dim 5 is a sound channel. It comes within 0.6 points of a plain channel of the same size and does far better than summing arbitrary groups. The likely reason is that each Q216D sum takes its values from one pole, so a single sender writes it. A random group mixes both senders' values into one number, which they must then coordinate. The Q216D grouping is the right kind of grouping, but it is not better than no grouping.
- The trit loses to plain four-state symbols. Its four states are fixed thresholds on the sums, so the senders cannot use them as freely as symbols they choose.
- Neuralese sent through Q216D was harder for an outsider to read than plain neuralese: 0.563 vs 0.651 for dim 5, and 0.463 vs 0.632 for the trit. The full Rocket reads almost perfectly (0.998) because it carries all 192 values.
- Together with the Part A results, the claim "Q216D makes neuralese readable" is not supported in any setting tested so far. Q216D works as a storage format and as a channel layout that costs little, but it adds neither readability nor performance.
