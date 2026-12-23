# Q216D Selective Recomputation — Reproduction and Notes

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's package `Q216D_Selective_Study.zip` (`calibrate.py`, `selective_study.py`, `validate_selective.py`, `blindspots.py`, `time_selective.py`, `Selective_Study.md`). It completes the selective-recomputation checker started in `q216d_selective.py`. All five scripts were rerun unchanged in the Claude cloud workspace; the engine is byte-identical to the project copy.

## Reproduction

`calibration.json`, `selective.json`, `validation.json` and `blindspots.json` match Oren's exactly (timings excluded).

| Fault (changed snapshots) | Circle | Selective, aligned | Full recompute |
|---|---:|---:|---:|
| Joint phase shift (1,188) | 0 | 1,188 | 1,188 |
| Cosine bias (1,111) | 988 | 1,111 | 1,111 |
| Random lane (1,034) | 607 | 740 (71.6%) | 1,034 |
| One matched lane (930) | 844 | 859 (92.4%) | 930 |
| Both matched lanes (1,066) | 187 | 331 (31.1%) | 1,066 |
| Noise off, wrong generator, frozen (1,200 each) | all | all | all |
| Shared wrong generator (1,200) | 0 | 0 | 0 |

Hold-out (seeds 39000–39007): phase shifts 1,152 / 1,152, cosine bias 1,062 / 1,062. False alarms 0 / 3,000 honest frames, including 600 at large clock offsets.

Timing (median µs, this machine / Oren's): circle 343 / 368; selective 381 / 402; full recompute 1,539 / 1,688. Selective ≈ 25% / 24% of a recompute.

## Correction to `q216d_selective.py`

The R7 argument used the decimal coefficient 0.15, but the engine multiplies by its Q32-rounded constant. The phase error grows with the clock, and at large offsets it rejected 466 of 600 honest frames at tolerance 16. Oren's aligned mode computes the angle with the engine's exact fixed-point product before calling sine (largest error 0.78 units, tolerance 1). **Use Oren's aligned mode;** the project copy of `q216d_selective.py` is superseded. The tolerance is empirical and should be re-validated on other platforms.

## Blind spots (reproduced)

Reversing the sign of one R3 or R4 signal, or changing R5 by 0.001, changed the thruster magnitude in 200 / 200 trials each, while every monitored snapshot stayed identical. Drains use |signal|, and the observer has no drain of its own. The next check must see signed contributions and the aggregate: for example, include each density's signed re/im in the snapshot and recompute the thruster sum (a cheap weighted addition).
