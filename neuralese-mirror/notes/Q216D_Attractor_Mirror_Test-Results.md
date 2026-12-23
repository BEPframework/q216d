# Q216D Attractor Mirror Test — Results (VOID-R5 → ATTRACTOR ← R5-VECTOR)

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 8–9, 2026*

Code: `q216d_attractor_mirror.py`. Run in the Claude cloud workspace (CPU, PyTorch) in 668 s: 5 seeds × 7 channels × 3,000 steps. Pass rules fixed in the code before the run.

**Idea (Nico).** The mirror state is an attractor, and both poles are pulled into it.

**Setup.** The VOID and VECTOR senders both see the whole object, as two views. VECTOR is stored inverted and mirrored, then flipped back. Each pole crosses its own noisy channel (sd 0.8 in training). One time in ten, the VECTOR sender is shown the wrong object. The mirror state starts at (VOID + VECTOR)/2 and runs 5 attractor steps over 12 density blocks of 3 values. The receiver sees only the result and picks 1 of 20 objects, on held-out objects. "Warning" is the AUC of the end-state distance between the two poles, each run through the attractor alone, for predicting the receiver's mistakes. "Corrupt" is the same distance used to flag the wrong VECTOR view.

## Results (means over 5 seeds)

| Channel | acc @0.4 | acc @0.8 | acc @1.2 | Readable | Warning AUC | Corrupt AUC |
|---|---:|---:|---:|---:|---:|---:|
| none (control) | 0.968 | 0.902 | 0.734 | 0.482 | 0.650 | 0.799 |
| Ψ_universe R9, as written | 0.970 | 0.905 | 0.737 | 0.490 | 0.658 | 0.802 |
| EQ-P wells (my construction) | 0.958 | 0.873 | 0.680 | 0.450 | 0.577 | 0.692 |
| Lorenz (Origin doc) | 0.964 | 0.901 | 0.716 | 0.443 | 0.662 | 0.810 |
| Double well | 0.936 | 0.818 | 0.568 | 0.387 | 0.594 | 0.745 |
| Modern Hopfield | 0.779 | 0.646 | 0.453 | 0.321 | 0.565 | 0.686 |
| Vector quantisation | 0.941 | 0.821 | 0.605 | 0.401 | 0.640 | 0.789 |

## Pass rules (at least 4 of 5 seeds against "none")

| Channel | R1: accuracy @0.8 | R2: warning |
|---|---:|---:|
| Ψ_universe R9 | 4 — pass | 4 — pass |
| EQ-P wells | 0 | 0 |
| Lorenz | 2 | 4 — pass |
| Double well | 0 | 0 |
| Hopfield | 0 | 0 |
| VQ | 0 | 2 |

## Reading

- **Ψ_universe passes both rules, but the pass does not come from an attractor.** As written, the R9 rule x ← min(x0 + 0.15x, 4) settles to x0 × (1 + 0.15 + … + 0.15⁵) ≈ 1.18 · x0 for values below the cap. That is a uniform rescaling. It carries the same information and gives the same ranking of disagreements as no attractor. Its margins are +0.003 accuracy and +0.008 warning AUC, which are the size of training-to-training variation. A rescale cannot create them, so this pass is not evidence that the attractor helps.
- **Lorenz, the strange attractor in Nico's Origin doc, is the one real lead.** It improved the warning on 4 of 5 seeds (0.662 vs 0.650) and the corrupted-view flag (0.810 vs 0.799) without costing accuracy at the trained noise level. A plausible mechanism is chaos acting as a disagreement amplifier: sensitive dependence pushes the two poles' trajectories apart when they start apart. The effect is small, and its readability was lower (0.443 vs 0.482).
- **Every multi-basin attractor hurt: EQ-P wells, double well, Hopfield and VQ.** Snapping noisy values to a few stable states threw away information that the receiver needed. The standard ones were not tuned here (basin count, sharpness, steps), and the Hopfield channel was clearly undertrained, so this says little about attractors in general. It does say that none helps as dropped in.
- **No attractor made the mirror state more readable.** The best readable score was Ψ, at 0.490 against 0.482 for no attractor.

## Next, if pursued

The test is Lorenz as a disagreement amplifier: a sweep of integration time and scaling, with two controls. One is a generic chaotic map, the logistic map, to see whether it is chaos in general or Lorenz specifically. The other is a learned disagreement detector, as the strong baseline.
