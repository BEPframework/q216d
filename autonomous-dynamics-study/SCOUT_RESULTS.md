# Q216D autonomous dynamics: exploratory scan

2026-12-21. Nicolas B. Quiroz, MD | Itoshiro Zuna LLC. Run by Claude.

**Status: exploratory.** Development seeds, no frozen rule, no held-out test. Use it to design the study, not as a finding. Engine unmodified (`q216d_fixed.py`, SHA-256 b9c88e07…). Scripts: `scout.py`, `analyze.py`, `coupled.py`; they import `adapter.py`, `tasks.py` and `reservoirs.py` from `reservoir-study/`.

## 1. The 12 densities do not influence each other

Reading the v3 code: densities share a clock and one random-number stream. No density reads another's state.

Test: two copies with random draws fixed per lane (so a change cannot shift the shared stream). At step 500 all eight ordinary lanes of density 1 were set to 0.02 or 1.0 in one copy. Over 3,000 steps, 7 runs: **the other 11 densities differed on 0 steps.**

Inside a density, disturbing one lane reached only lanes 1 and 9, the two that can carry R9 (the only formula that reads the previous magnitude). One seed.

Consequence: v3 cannot produce coordination between densities beyond a shared clock. Residual correlation between density magnitudes, with the clock average removed, was 0.031. Circularly shifted (independent) versions gave 0.031.

## 2. It recovers exactly after a disturbance

In the same 7 runs, the disturbed density became bit-for-bit identical to the undisturbed copy again after 206 to 1,074 steps. This needs the per-lane draws; the native engine draws from one sequential stream and was not tested for it. Recovery also occurred in the one run without restoration. A stateless noise function recovers at once, so this is not yet an advantage.

## 3. Activity by mechanism (8 seeds × 5,000 steps)

| Arm | Median 500-step magnitude range | Share of variance from the clock | Correlation between densities |
|---|---|---|---|
| Full | 0.893 | 0.35 | 0.031 |
| Shuffled pairing | 1.015 | 0.38 | 0.031 |
| Switching off | 0.884 | 0.48 | 0.028 |
| Restoration off, switching on | 0.330 | 0.32 | 0.044 |
| Both off | 0.311 | 0.39 | 0.040 |

Restoration drives the activity, as in the earlier study. The original pairing is not better than a shuffled one.

## 4. A cheap imitator matches it on these measures

Imitator: sines at the clock's frequencies plus a five-term autoregression with resampled shocks, fitted per density on 4 seeds and compared with 4 other seeds.

| Measure | Q216D, held-out seeds | Imitator |
|---|---|---|
| Median 500-step range | 0.889 | 0.888 |
| Clock share of variance | 0.347 | 0.357 |
| Correlation between densities | 0.034 | 0.032 |
| Spectral entropy | 0.621 | 0.616 |
| Autocorrelation at 10 steps | 0.290 | 0.287 |
| Kurtosis of step changes | 11.4 | 9.1 |

Cost in plain Python: engine 1,857 µs per step, 96 plain reset units 27 µs, a simplified 12-channel version of the imitator 6 µs. The imitator was fitted to the engine, and these are summary measures; a trained classifier might still tell them apart.

## 5. It has a working activity dial

Constant input through the existing `ext_boost` port, on for the middle third (4 seeds each):

| Boost | Flips per step before / during / after | Mean stability before / during / after |
|---|---|---|
| 1 | 1.80 / 1.38 / 1.70 | 0.35 / 0.43 / 0.37 |
| 2 | 1.80 / 1.00 / 1.71 | 0.35 / 0.50 / 0.36 |
| 4 | 1.80 / 0.41 / 1.69 | 0.35 / 0.67 / 0.37 |
| 8 | 1.80 / 0.01 / 1.71 | 0.35 / 0.91 / 0.37 |

Activity falls smoothly as the boost rises, and comes back when it is removed. No comparator was run.

## 6. Linking the densities creates local coordination

Each density's boost was set to g × (mean stability of its two ring neighbours − its own). Engine internals unchanged; 4 seeds × 3,000 steps.

| g | Neighbour correlation of stability | Neighbour correlation of magnitude |
|---|---|---|
| 0 | −0.02 | 0.01 |
| 10 | 0.15 | 0.02 |
| 40 | 0.35 | 0.03 |
| 100 | 0.42 | 0.03 |
| 40, switching off | 0.30 | 0.04 |
| 40, restoration off | 0.39 | 0.06 |

Coordination appears in stability, barely in magnitude, and does not need pole switching or restoration. Coupling any set of units this way would be expected to do the same, so the comparators below matter. This coupling can give a negative boost, which is outside the assumption of the Lean stability results.
