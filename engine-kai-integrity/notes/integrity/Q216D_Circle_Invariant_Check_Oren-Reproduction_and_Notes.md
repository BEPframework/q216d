# Q216D Circle Invariant Check — Reproduction and Notes

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's package `Q216D_Circle_Study.zip` (`circle.py`, `holdout.py`, `timing.py`, `Circle_Study.md`). It implements the cos² + sin² invariant proposed in `Q216D Paired-Strand Check (Oren) - Reproduction and Notes.md`. Rerun unchanged in the Claude cloud workspace; its engine `q216d_fixed.py` is byte-identical to the project copy.

## 1. Reproduction

All counts in `circle.json` and `holdout.json` match Oren's exactly (the harness also asserts that the earlier `strand.json` counts are reproduced).

| Fault | Visible / attempted | Group R2 and R3 | + amplitude limit | + circle identity | Full recompute |
|---|---:|---:|---:|---:|---:|
| Random lane | 1,034 / 1,200 | 498 | 499 | 607 (58.7%) | 1,034 |
| One matched side | 930 / 1,085 | 825 | 825 | 844 (90.8%) | 930 |
| Both matched sides equally | 1,066 / 1,085 | 47 | 49 | 187 (17.5%) | 1,066 |
| All cosine lanes in a density with sine | 1,111 / 1,200 | 0 | 10 | 988 (88.9%) | 1,111 |
| Joint phase shift | 1,188 / 1,200 | 0 | 0 | 0 | 1,188 |
| Shared wrong generator | 1,200 / 1,200 | 0 | 0 | 0 | 0 |

Hold-out (seeds 39000–39007, other phase offsets, any density): 1,062 visible cosine faults, 701 caught (66.0%); 0 false alarms on 2,400 honest steps across both sets.

Median time per check (µs), this machine / Oren's: grouping 323 / 378; + bounds 330 / 387; + circle 338 / 391; full recompute 1,444 / 1,846. The circle adds about 4% to the checker, which stays near 21–23% of a recompute.

## 2. Notes

- **Why it works.** Default v3 uses unit amplitude, so in any density with both a cosine lane (R2 or R3) and a sine lane (R4), the two ideal drains lie on a circle of known radius B = 0.035 (in Q32). The checker infers an interval for each drain from the stability update and rejects if the intervals cannot meet that circle. It checks one function against a different one, which is why it catches faults that hit every copy of the cosine.
- **What it cannot see.** A joint phase shift keeps cos² + sin² = 1. Drains use |signal|, so sign errors are invisible. It relies on unit amplitude being known.
- **The ±2 fixed-point margin is empirical.** It held on these 2,400 honest steps, but there is no proven bound on the engine's fixed-point cos/sin rounding. Before relying on it, bound |cos_q² + sin_q² − 1| for the engine's fcos/fsin over all inputs, or derive the margin from that bound.

## 3. Next step: phase, by selective recomputation

The rotation identities need the previous step's signed cos and sin, but the checker only ever sees magnitudes (drains). A simpler route: θ = ω·tₛ + φ is known exactly from the trusted step counter, the density's frequency multiplier and the parameters. So the checker can compute the expected |cos θ| and |sin θ| itself, using an independent floating-point implementation with a stated tolerance, and compare them with the drain intervals. That catches phase shifts and costs a few trigonometric calls per density.

More generally: recompute the cheap representations independently (R2–R5 and R7 are one or two trigonometric or exponential calls each), and use the inverted drain intervals only for the expensive ones (R1 Mandelbrot iteration, R6, R8, R9). This "selective recomputation" should catch almost everything a full recompute catches in the cheap lanes, at a fraction of its cost. Shared wrong generator state still needs an independent source.
