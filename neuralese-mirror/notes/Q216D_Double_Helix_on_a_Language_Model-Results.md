# Q216D Double Helix on a Language Model — Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 9, 2026*

Code: `q216d_helix_colab.py`. Run by Nico on Google Colab (T4) in 130 s. The numbers come from the run's printed output.

**Mapping.** Qwen2.5-0.5B's 24 layers are read as 12 densities of 2 layers. VOID is the bottom-up strand from the input side; VECTOR is the top-down strand from the word-anchored output side. Mirror crossings pair density k with density 13 − k. Each strand is read in word space with the model's own unembedding (logit lens), over the 50 words the model most expects. The attractor takes the product of the two strands' distributions and pulls it toward one word for 5 steps. The target is whether the model's arithmetic answer is correct (4,000 problems; model accuracy 15.05%). Scores are cross-validated logistic AUC.

## Results

| Features | AUC |
|---|---:|
| Baseline confidence (final probability, entropy, margin) | 0.745 |
| Mirror crossings (6 pairs × 3 features) | 0.667 |
| Random layer pairs, mean / 95th percentile (40 draws) | 0.656 / 0.707 |
| Adjacent pairs | 0.645 |
| Baseline + mirror | 0.747 |
| Baseline + random, mean / 95th percentile | 0.746 / 0.752 |
| Baseline + adjacent | 0.747 |

**P1 (mirror beats the random 95th percentile): FAIL**, 0.667 against 0.707. **P2 (baseline + mirror beats baseline + random 95th percentile): FAIL**, 0.747 against 0.752.

Share of problems whose mirror basin is already the model's final word: D1↔D12 0.278, D2↔D11 0.019, D3↔D10 0.020, D4↔D9 0.003, D5↔D8 0.0003, D6↔D7 0.000.

## Reading

- The helix pairing is no better than random pairings of layers at revealing whether the model will be right. It scores at the random mean and adds about 0.002 over the model's own confidence.
- Nothing becomes visible at the centre. The mirror product requires both strands to agree, and in this small model the middle layers do not yet express the answer in word space. Only the crossing that includes the top layer shows it (27.8%).
- Limitation: the logit lens reads middle layers of small models poorly. A *tuned* lens (a learned translator per layer) reads them much better, but it is learned, so any visibility it gave would come from the learning, not the helix.
- Across six tests (fixed readout, two-layer mirror, three-AI channel, learned observer, attractor mirror, and this helix on a real model), Q216D's structure has not improved readability over controls. What has held up: storage almost without loss, tamper detection, and the mirror as a disagreement detector between two redundant views.
