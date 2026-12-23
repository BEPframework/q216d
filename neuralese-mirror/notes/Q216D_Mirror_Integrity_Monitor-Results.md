# Q216D Mirror Integrity Monitor — Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 9, 2026*

Code: `q216d_mirror_monitor.py`. Run in the Claude cloud workspace (NumPy) in 26 s: 5 seeds × 20,000 trials per fault. The pass rule was fixed in the code before the run.

**Claim tested.** VOID and VECTOR are two redundant views of one stored message: one thruster of 12 densities × 8 dims × 2 poles = 192 values, with VECTOR stored inverted and mirrored, then flipped back. The two views are compared density by density. The claim is that a fault in one view is caught, that the Q216D layout catches density-confined faults better than layouts without it, and that it names the density that failed. Each view has its own noise (sd 0.12). Every detector's threshold is set so that 0.5% of fault-free trials are flagged.

## Detection rate at 0.5% false alarms (means over 5 seeds)

| Fault (in one view) | Q216D groups | Pressure (dim-5 sums) | Global, no layout | Single values | Random groups, mean / best of 20 |
|---|---:|---:|---:|---:|---:|
| F1 whole view replaced | 1.000 | 0.990 | 1.000 | 1.000 | 1.000 / 1.000 |
| F2 one density replaced | **0.986** | 0.351 | 0.908 | 0.915 | 0.849 / 0.862 |
| F3 one group shuffled (sum unchanged) | **0.821** | 0.005 | 0.420 | 0.639 | 0.511 / 0.528 |
| F4 every group shuffled | 1.000 | 0.005 | 1.000 | 1.000 | 1.000 / 1.000 |
| F5 16 values scattered | 0.851 | 0.130 | 0.907 | **0.914** | 0.847 / 0.859 |
| F6 small drift (+0.04) | 0.010 | 0.027 | 0.024 | 0.007 | 0.009 / 0.012 |
| F7 both views wrong (common mode) | 0.005 | 0.005 | 0.006 | 0.005 | — |

Localization: the top-scoring Q216D group named the failed density in **99.9%** of F2 faults and **94.2%** of F3 faults.

**Pass rule** (Q216D groups beat both global and the best random partition on F2 and F3, on at least 4 of 5 seeds): **PASS, 5 of 5 seeds on both.**

## Combined detector (added and rerun Dec 9; fresh random draws, so figures differ in the third decimal)

The combined detector takes the larger of the Q216D-group score and the single-value score, each divided by its own fault-free 99.5% level, and its threshold is reset to 0.5% false alarms.

| Fault | Q216D groups | Single values | Combined |
|---|---:|---:|---:|
| F2 one density replaced | 0.986 | 0.916 | 0.984 |
| F3 one group shuffled | 0.817 | 0.637 | 0.802 |
| F5 16 values scattered | 0.848 | 0.915 | 0.910 |
| F6 drift | 0.010 | 0.008 | 0.009 |

The combined detector stays within 0.015 of the best single detector on every fault, at the same false-alarm rate. It is the one to use in practice. The pass rule still passed, 5 of 5 on both faults.

## Reading

- This is the first test in this series that the Q216D layout passes against proper controls. When a fault is confined to a density, comparing the two views density by density catches it more often than any layout-free or random-group detector, and it names the density that failed.
- The reason is matched grouping. A detector whose groups line up with the way faults occur concentrates the evidence, and a random grouping dilutes it. The advantage is therefore real *if faults follow densities*, as they would when a thruster stores or transmits each density as its own unit. Whether real Q216D storage fails that way is the key open question.
- The dim-5 pressure sums are blind to any change that keeps the sums. On F3 and F4 they flag no more than the false-alarm rate (0.5%). It is the full mirror comparison that works.
- Q216D groups lose where faults do not follow densities: on scattered faults (F5), the single-value and global detectors win. The combined detector covers both cases.
- No detector sees a small uniform drift (F6) at this noise level, and none can see a common-mode fault (F7), where both views are wrong together. These limits are expected; F7 needs an independent source.
- For exact digital storage, the mirror is the wrong tool. Two bit-identical copies, or a per-density hash (KAI-01 `dual_hash`, which caught 82,944 of 82,944 single-bit flips in the B2 tests), catch every change exactly and also say where. The mirror monitor earns its place where the two views legitimately differ by noise: analog signals, two model passes, two sensors or two channels.
- The messages here are synthetic, from a seeded encoder rather than a trained model. The detection results depend only on the two views and the fault pattern, not on what the message means.

## Next

1. Run it on real hidden states: `q216d_save_states_colab.py` saves Qwen states. Store them as two noisy Rocket views, inject density-level and scattered faults, and measure detection.
2. Measure the downstream benefit: how much damage gating on the monitor prevents, using a probe's accuracy on accepted states against corrupted states let through.
