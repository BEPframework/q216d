# Measured 500-step ranges by condition

Each row contains four seeds, four windows per seed and 12 densities. All ranges are in engine magnitude units.

## Original draw order

| Switch | Restore | Min | Median | Max | Seed 216 median | 217 | 218 | 219 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| On | On | 0.54629 | 0.86667 | 1.36509 | 0.86994 | 0.85243 | 0.90289 | 0.86222 |
| Off | On | 0.63371 | 0.87879 | 1.22820 | 0.85381 | 0.88824 | 0.87666 | 0.89656 |
| On | Off | 0.20827 | 0.32918 | 0.60513 | 0.31576 | 0.32737 | 0.34575 | 0.34128 |
| Off | Off | 0.19369 | 0.31859 | 0.58351 | 0.31771 | 0.34365 | 0.31553 | 0.31211 |

## Matched per-lane draws

| Switch | Restore | Min | Median | Max | Seed 216 median | 217 | 218 | 219 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| On | On | 0.56444 | 0.86513 | 1.45990 | 0.86600 | 0.86126 | 0.86668 | 0.86165 |
| Off | On | 0.64423 | 0.87616 | 1.21597 | 0.86105 | 0.87755 | 0.88518 | 0.87115 |
| On | Off | 0.21150 | 0.33427 | 0.56169 | 0.32870 | 0.32012 | 0.34258 | 0.32623 |
| Off | Off | 0.21134 | 0.31113 | 0.49216 | 0.30875 | 0.32254 | 0.29433 | 0.30531 |

### Paired differences

Each comparison subtracts the disabled condition from the enabled condition for the same seed, block and density.

| Intervention | Median difference | Positive | Negative | Tied |
|---|---:|---:|---:|---:|
| Restore with switch on | +0.52620 | 192 | 0 | 0 |
| Restore with switch off | +0.56539 | 192 | 0 | 0 |
| Switch with restore on | -0.00681 | 90 | 102 | 0 |
| Switch with restore off | +0.01469 | 126 | 66 | 0 |
