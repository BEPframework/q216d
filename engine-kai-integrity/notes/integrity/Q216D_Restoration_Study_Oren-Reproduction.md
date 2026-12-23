# Q216D Restoration Study — Reproduction

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's `Q216D_v5_Restoration_Study.zip` (Analysis.md, normal.py, aligned.py, bounds.py, summarize.py, outputs). **Reproduced by Claude on December 14, 2026** on the unmodified engine (SHA-256 b9c88e07…).

| Output | Match |
|---|---|
| normal.json (original draw order, clock and noise on, seeds 216–219, 192 windows per arm) | Identical |
| aligned.json (same noise and flip draws per lane in all arms) | Identical |
| Results.md | Identical apart from Windows line endings |
| bounds.py (exact rational arithmetic) | Pass: lower bound 2^−730.6, upper bound 2^−679.8 |

## Results (500-step window ranges, normal operation)

| Pole switching | Restoration | Median range (original draws) | Median range (matched draws) |
|---|---|---:|---:|
| On | On | 0.867 | 0.865 |
| Off | On | 0.879 | 0.876 |
| On | Off | 0.329 | 0.334 |
| Off | Off | 0.319 | 0.311 |

Paired, matched draws (192 windows): restoration increased the range in 192 of 192 with switching on (median +0.526) and 192 of 192 with switching off (+0.565). Switching with restoration on: 90 up, 102 down (median −0.007). Switching with restoration off: 126 up, 66 down (+0.015).

## Reading
- The +0.55 stability restoration is the dominant source of variation under normal operation as well as with the clock frozen. The VOID/VECTOR pole switch has no consistent effect on this measure.
- With both mechanisms removed, clock and noise still leave a median range of about 0.32.
- Correction to Claude's earlier statement: the minimum 500-step range depends on where the windows fall; Oren's windows (from step 500) reach 0.546, so "at least 0.57 per window" applies only to Claude's original sampling (steps 2,000–20,000).
- Improved event probability for the sustained-variation proof: between 2^−731 and 2^−679 per opportunity under independent draws. Still not an estimate for the real SplitMix64 stream.
- Related prior work on threshold resets with escape noise and event-triggered increments: Gerstner et al., Neuronal Dynamics, sections 9.1 and 6.1 (https://neuronaldynamics.epfl.ch/online/Ch9.S1.html, https://neuronaldynamics.epfl.ch/online/Ch6.S1.html).
