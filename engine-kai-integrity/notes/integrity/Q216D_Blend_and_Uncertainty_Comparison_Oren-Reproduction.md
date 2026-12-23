# Q216D Blend and Uncertainty Comparison — Reproduction

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's `Q216D_Blend_Comparison.zip` (uncertainty.py, compare.py, check_batch.py, cost.py, Study.md, outputs). Controller, plant and monitor files are byte-identical to the control-integrity study. **Reproduced by Claude on December 14, 2026** (cloud workspace, Python 3.13, NumPy 2.5).

## Reproduction status

| Output | Match |
|---|---|
| Raw score arrays (tau and mixed, calibration and test; 9,600 episodes) | Differences below 3e-11 |
| comparison.csv: all detection, early-alarm and clean-alarm counts (120 rows) | Identical; stored thresholds differ below 6e-12 |
| paired_intervals.csv (bootstrap intervals) | Identical |
| check.json (batched code vs the original scalar simulation) | Identical; also reproduces Claude's blend test exactly (mirror 17 within 1 s, 19 false alarms; plain blend a = 0.5 15 and 18) |
| cost.json | Same ordering: EMA and blends about 2 µs, mirror and shuffled about 23 µs here (Oren about 2.5 and 59 µs) |

## Key results (frozen thresholds, 40 of 800 clean calibration episodes; detections within 1 s out of 2,400)

| Model error | Mirror | Shuffled | Plain blend a = 0.1 | EMA |
|---|---:|---:|---:|---:|
| Confinement time only | 971 | 952 | 971 | 1,292 |
| Mixed (time, lag, delay, noise) | 792 | 763 | 794 | 1,166 |

At matched observed false-alarm rates the mirror led the plain blend by 1.13 points and the shuffle by 2.29 points under mixed error. With frozen thresholds, the fair setting, the lead over the plain blend vanished (−0.08 points, interval −0.98 to 2.17). The a = 0.1 blend was picked after comparing three blends, and the intervals are not adjusted for multiple comparisons.

## Reading
Consistent with Claude's equal-false-alarm study (`Q216D Controller Monitoring at Equal False-Alarm Rates and Signed Engine Check - Results`): conventional EMA detects best at every false-alarm level; the mirror monitor ties a one-filter blend at about 10× the cost. This branch is closed.
