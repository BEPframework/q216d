# Q216D paired monitoring under model uncertainty

Itoshiro Zuna LLC | Simulation study | December 14, 2026

## Recommendation

Use the simple exponential moving average (EMA) of model residuals for these simulated sensor and power faults. Keep a separate check for incorrect controller decisions. A single-filter blend came close to the 108-filter monitor. Mirror switching showed a small gain over one shuffle under some conditions, insufficient to establish a general Q216D advantage.

## Frozen thresholds

Each monitor targeted 40 alarms in 800 clean calibration episodes. Actual clean alarms below are on 800 different episodes. Each fault has 800 trials per setting. Detection requires the first alarm between onset and one second later inclusive. Earlier alarms count as failures. The total includes three equally weighted sensor and power faults.

| Error setting | Method | Clean alarms | Sensor drift | Stuck | Power fade | Total / 2400 |
|---|---|---:|---:|---:|---:|---:|
| Confinement | Mirror |48|295|400|276|971|
| Confinement | Shuffle |53|296|386|270|952|
| Confinement | Plain blend .1 |59|302|401|268|971|
| Confinement | EMA |53|392|542|358|1292|
| Mixed | Mirror |34|154|390|248|792|
| Mixed | Shuffle |44|152|378|233|763|
| Mixed | Plain blend .1 |46|163|388|243|794|
| Mixed | EMA |42|272|539|355|1166|

A fourth fault, raw command drift, was evaluated separately. The observer sees the actual command and can correctly predict the response to an incorrect decision. With mixed errors mirror flagged 2/800 command drifts by one second, plain blend .1 flagged 3 and EMA flagged 10. These alarms could be incidental. No duplicate or frozen-value assertion is included in the filter comparison.

## Equal observed false-alarm rates

This secondary comparison uses clean test scores to select thresholds giving exactly 40 alarms in 800 clean episodes each. It describes a trade-off curve. Only the first table measures performance at independently frozen thresholds.

| Monitor | Confinement / 2400 | Mixed / 2400 | Median microseconds |
|---|---:|---:|---:|
| Mirror |961|807|58.8|
| Shuffle |923|752|59.0|
| Plain blend .5 |897|714|2.6|
| Plain blend .1 |932|780|2.6|
| Plain blend .02 |824|677|2.55|
| EMA .1 |1262|1164|2.5|

For mixed errors, mirror gained 1.125 percentage points over plain blend .1 at matched rates, with exploratory paired 95% bootstrap interval 0.08 to 2.54. With frozen thresholds the difference was -0.08 points (-0.98 to 2.17). Against shuffle the differences were 2.29 (1.21 to 3.29) and 1.21 (-0.17 to 2.79). EMA beat mirror at 1%, 5% and 10% matched targets in both settings. The .1 blend is highlighted after comparing all three blends. Intervals are unadjusted for multiple comparisons. Similar totals cannot establish equivalence.

## Design

The original connected controller uses 12 banks of 9 smoothing filters and PI feedback on an illustrative reduced plant. This study evaluates that adapter, without the full Q216D thruster or any physical tokamak data. The controller stays fixed. Every monitor receives the same standardized model residual z. Mirror combines 75% z and 25% selected bank mean. Plain blends substitute one EMA initialized with the first observation. Standalone EMA starts at zero with coefficient .1, following the earlier study. Shuffle changes filter partners while preserving bank size. Raw residual, fixed bank, bank alone and CUSUM results are included.

Confinement time has an episode-specific uniform relative error from -5% to +5%. Mixed adds independent observer lag error up to 15%, rounded uniform delay error up to two 10 ms steps, and assumed noise standard deviation error up to 20%. The simulated plant stays unchanged. Scheduled changes and nominal disturbances remain known. Each six-second episode has 300 controller steps. Sensor drift reaches 0.12 MJ, power fades by 22% and command drift reaches 0.5 MW over 100 steps. The stuck sensor repeats the preceding reading.

There are 9600 episodes across two error settings and eight scenarios. Each setting has 800 clean calibration runs plus 800 new seeds with clean and four faulty variants. Shared seeds preserve noise and mismatch across methods and faults. The 1500 bootstrap draws resample seed groups within scenario, keeping faults paired and recalculating cutoffs. Frozen comparisons resample calibration separately. Timing uses randomized order, 2240 measured scalar steps per monitor including the observer and two model advances, excluding primary control and logging.

## Reproduce

The batch simulator matched the original scalar trajectories and six scores across 40 scenario/fault checks within 2.85e-13. The earlier deterministic +5% mismatch study reproduced 15/96 drift detections by one second and 18/64 false alarms for blend .5, versus 17/96 and 19/64 for mirror. Blend .1 gave 26/96 and 25/64.

Extract and run with Python 3.14 and NumPy 2.4.4, assertions enabled.

~~~text
python check_batch.py
python uncertainty.py
python compare.py
python cost.py
~~~

The included NPZ files allow running compare.py directly. Axes are scenario, fault, score window (pre-onset, onset through one second, whole episode), seed and method. comparison.csv includes early and eventual counts. paired_intervals.csv reports percentage points. check.json stores the original comparison and cost.json stores timing quartiles.
