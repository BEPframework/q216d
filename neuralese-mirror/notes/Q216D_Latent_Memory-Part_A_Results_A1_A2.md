# Q216D Latent Memory — Part A Results (A1, A2, mirror v3)

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 8, 2026*

Plan: `Q216D Latent Memory - Readable and Sealed Layers (test plan).md`, Sections 3, 4 and 6. Code: `q216d_neuralese_A1A2_colab.py` v2 and `q216d_mirror_v3_colab.py`. Both were run by Nico on Google Colab (T4 GPU).

**Setup.** Qwen2.5-0.5B-Instruct, frozen. 4,000 problems of the form "a + b − c", with a few-shot prompt. Model accuracy was 15.6%, and every answer was parsable. Hidden states were taken at the last prompt token, at layer 12 (middle) and layer 22 (late). Probes are ridge classifiers, scored by 5-fold balanced accuracy.

(v1, the first run, is set aside. The model scored 3.5%, so the "correct" target was nearly one class, and logistic probes took 24 minutes per seed.)

## A1 — information kept (ridge R² of h from the representation, held out; v2, 5 seeds)

| Layer | F (free) | S (strict inverse) | C1 (no structure) | Gap F | Gap S |
|---|---:|---:|---:|---:|---:|
| Middle | 0.9965 | 0.9945 | 0.99996 | 0.0035 | 0.0055 |
| Late | 0.9929 | 0.9858 | 0.99999 | 0.0071 | 0.0142 |

The pre-set rule is that being within 0.01 of C1 counts as costing nothing. F passes at both layers. S passes at the middle layer and fails at the late layer. No variant gains over C1.

## A2 — observer seat (v2: one projection of one layer; means over 5 seeds)

| Layer | Target | Chance | Dim 5 (288) | Dim 5 + trit (864) | Random 288 mean / p95 | Full Rocket | Raw h |
|---|---|---:|---:|---:|---:|---:|---:|
| Middle | correct | 0.500 | 0.546 | 0.560 | 0.541 / 0.548 | 0.578 | 0.568 |
| Middle | first digit | 0.111 | 0.254 | 0.263 | 0.253 / 0.260 | 0.314 | 0.276 |
| Late | correct | 0.500 | 0.551 | 0.574 | 0.550 / 0.559 | 0.621 | 0.590 |
| Late | first digit | 0.111 | 0.441 | 0.456 | 0.438 / 0.449 | 0.520 | 0.489 |

Pre-set verdict (dim 5 beats p95 on at least 4 of 5 seeds): **FAIL in all four rows** (1, 0, 0 and 1 of 5). Dim 5 + trit beat the p95 on 5, 4, 5 and 4 seeds, but against slices a third its size. v3 below tests that fairly.

## v3 — the mirror as up and down (two layers as two views)

Nico's idea: VOID-R5 and VECTOR-R5 are up and down, one normal and one inverted, and meaning sits where the flipped-back views disagree. VOID is the middle layer through a fixed projection; VECTOR is the late layer through the same projection, stored inverted and mirrored (d → 10 − d). Readouts: the disparity (1,152 values), its state form (void-high / vector-high / agree, 3,456 one-hot), and dim 5 + trit (864). Controls: mispaired disparity (20 draws), random slices of the same size (40 draws), and random groupings (20 draws). A smoke test on synthetic data, where the target depended on how two views differ, gave mirror 0.764 vs mispaired 0.631 vs slices 0.627, so the test can detect such a signal when there is one.

Seeds 1 and 2 of 5, from Nico's Colab output (the run had not finished):

| Seed, target | Mirror vs mispaired p95 / slices p95 | Mirror states vs mispaired p95 | Dim 5 + trit vs grouped p95 / slices p95 | Both views |
|---|---|---|---|---:|
| 1, correct | 0.597 vs 0.610 / 0.611 | 0.557 vs 0.574 | 0.573 vs 0.583 / 0.599 | 0.608 |
| 1, first digit | 0.489 vs 0.497 / 0.493 | 0.306 vs 0.329 | 0.405 vs 0.425 / 0.476 | 0.509 |
| 2, correct | 0.596 vs 0.611 / 0.608 | 0.579 vs 0.581 | 0.571 vs 0.576 / 0.596 | 0.615 |
| 2, first digit | 0.490 vs 0.501 / 0.493 | 0.326 vs 0.326 (tie) | 0.430 vs 0.430 (tie) / 0.477 | 0.505 |

Each pass rule needs wins on 4 of 5 seeds. Every readout has lost or tied on both of the first two seeds, so it can win at most 3. **P1, P2 and P3 fail for both targets, whatever seeds 3–5 show.**

## Reading

- As a storage format, the free Rocket keeps the hidden state almost losslessly. Its structure costs little and adds nothing measurable.
- Dim 5 as a pressure sum compresses the other dimensions and does not concentrate meaning.
- The up/down disparity between two real views carries no more than wrongly paired values or random values of the same size. In the fair test, the trit's v2 lead disappears.
- Per the plan (Section 7), A3 and A4 run only if A2 passes, so they were not run.
- This covers fixed rules on one small model (plan Section 8). A learned readout would beat random slices by construction, so it would not count as evidence for Q216D. Do not describe dim 5 as an interpretability readout in any filing or paper.
