# Selective propagation: exploratory test (rule written before running, 22 December 2026)

**Question.** Does the observer gate contain a one-density disturbance while still passing a change that two neighbours share, better than simple rules?

**Events** (pulse size 8, steps 600-700, ring of 12, link gain 40, fixed random draws):
- *Single:* one density j is pulsed. We measure its two neighbours.
- *Shared:* densities k-1 and k+1 are both pulsed. We measure k, the density between them.

**Measures**, over steps 600-800, each as response divided by the average response of the pulsed densities:
- Single response (lower = more containment)
- Shared response (higher = more following)
- **Selectivity = shared / (2 x single).** A linear link gives about 1. Above 1 means it favours shared changes.

**Link rules.**
- plain: average of neighbour differences
- observer: weight 3:1 when observer labels agree / disagree (the earlier rule)
- wrong observer: same, with labels from shuffled densities
- difference gate: weight 3:1 when the stability difference is below / above a threshold
- median: move toward the median of itself and its two neighbours (a standard robust-consensus idea)

Each rule runs on Q216D and, where it applies, on plain reset units. Weights are rescaled so the average weight without a pulse is 1, measured at gain 40. The difference threshold is set so its open share equals the observer gate's. Calibration uses seeds 70000+, the test uses 80000+, 1,920 paired trials.

**The observer gate is a real lead only if** both hold, with 95% paired bootstrap intervals:
1. its selectivity is higher than the wrong-observer gate's, and
2. its selectivity is higher than the difference gate's and the median rule's, on Q216D and on plain reset units.
Otherwise the lead is closed for this setup.
