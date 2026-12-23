# Q216D Control Integrity Study — Reproduction and Blend Test

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's `Q216D_Control_Integrity.zip` (plant.py, controllers.py, monitor.py, confirm.py, mismatch.py, timing.py, combined_time.py, outputs and Control_Study.md). **Reproduced by Claude on December 14, 2026** in the cloud workspace (Python 3.13, NumPy 2.5). Code reviewed first: plain Python/NumPy, no network, writes only its own CSV/JSON.

## Scope, as the code itself states

- `controllers.py` header: "New paired measurement-filter/controller adapter. Not original Q216D engine." It is a 12 × 9 bank of exponential filters with mirror-partner switching (column j ↔ 8 − j) feeding a PI controller.
- `plant.py`: a reduced two-state energy balance with delay and actuator lag, illustrative parameters, not fitted to a tokamak. Linear between switches; nonlinearity comes from saturation, rate limits and conditional integration.
- TLCT (Toroidal Log-Chirplet Transform) is Nico's encoder project, not a controller; it is not involved.

## Reproduction status

| Output | Match with Oren's files |
|---|---|
| monitor.json summary (96 seeds × 5 fault types × 9 monitors) | Identical |
| episodes.csv: every first-alarm time in all 480 episodes | Identical (two float columns differ in the 15th digit) |
| Thresholds | Identical to about 1e-15 |
| confirmation.csv / confirmation.json (64 fresh seeds) | Identical |
| mismatch.csv (5% confinement-time error) | Identical: EMA 64, CUSUM 64, mirror 19, shuffled 22, raw innovation 8 of 64 clean episodes alarmed |
| combined_time.json | Same ordering; here EMA 22.7 µs, mirror 42.2, shuffled 42.0 (Oren 35.9 / 68.6 / 68.8) |

## Why the mirror monitor behaves as it does

The mirror monitor feeds the standardized innovation z into the Paired bank with blend 0.25. Its score is

  |0.75 · z + 0.25 · (mean of the selected filter outputs)|,

so it is three-quarters raw innovation. Its clean-calibrated threshold is therefore high, like the raw innovation's. That makes it slower to detect slow drifts and less sensitive to a constant bias from model error. The 108 filters and the mirror switching contribute only the 25% term.

## Extension: plain blends without Q216D structure

Same calibration rule (maximum clean score over Oren's 80 calibration runs), same 96 test seeds, same 64-episode mismatch arm. New monitors use one ordinary EMA of z instead of the bank: |0.75 z + 0.25 EMA_a(z)|. Script: `q216d_control_blend_test.py` (run from Oren's study folder).

Cell = detections after onset out of 96 / detections within 1 s, median delay. Last column = clean episodes alarmed when the model's confinement time is 5% wrong (out of 64).

| Monitor | Sensor ramp | Stuck sensor | Power fade | Mismatch false alarms |
|---|---|---|---|---:|
| Raw innovation | 88 / 3, 1.60 s | 95 / 41, 1.10 s | 95 / 10, 1.52 s | 8 |
| **Q216D mirror** | 93 / 17, 1.38 s | 94 / 43, 1.06 s | 94 / 32, 1.12 s | **19** |
| Shuffled mirror | 93 / 20, 1.32 s | 94 / 43, 1.06 s | 94 / 32, 1.11 s | 22 |
| Unswitched bank (fixed) | 94 / 13, 1.43 s | 95 / 41, 1.10 s | 95 / 22, 1.20 s | 14 |
| **Plain blend, a = 0.5** | 94 / 15, 1.37 s | 95 / 41, 1.08 s | 95 / 28, 1.16 s | **18** |
| Plain blend, a = 0.1 | 95 / 26, 1.18 s | 95 / 43, 1.08 s | 95 / 32, 1.10 s | 25 |
| Plain blend, a = 0.02 | 95 / 12, 1.40 s | 95 / 41, 1.10 s | 95 / 21, 1.24 s | 22 |
| EMA (Oren's conventional) | 96 / 95, 0.46 s | 96 / 85, 0.31 s | 96 / 95, 0.64 s | 64 |

Command drift: no model-based monitor catches it (duplicate execution catches 96/96).

## Reading

1. **All monitors sit on one trade-off curve.** More smoothing gives faster detection of slow faults and more false alarms under model error: raw innovation (8 false alarms, slowest), the blends and the mirror (14–25, middle), EMA (64, fastest). This is the standard sensitivity–robustness trade-off of residual monitors.
2. **The mirror monitor is on that curve, not above it.** A single-line blend with one ordinary filter (a = 0.5) matches it within noise on every column: 18 vs 19 false alarms, 1.37 vs 1.38 s on ramps. It costs about 3 µs instead of about 40–60 µs.
3. **Mirror vs shuffled pairing makes no difference**, as Oren found.
4. So the "robustness to model uncertainty" signal is explained by the 75/25 blend, not the Q216D structure. The fair follow-up Oren proposes (all monitors compared at equal false-alarm rate, under randomized model error) is the right test; on this evidence the plain blend is the baseline the mirror must beat.

## Scorecard after three external benchmarks

| Area | Result |
|---|---|
| Internal Q216D computational integrity checks | Work; they map to known families (ABFT, selective recomputation, invariants, model-based checks) |
| Independent reproduction of Oren's packages | Successful for every package so far |
| Matrix multiplication | No Q216D advantage |
| FFT | No Q216D advantage |
| Nonlinear controller monitoring | No Q216D advantage; plain blend reproduces the mirror's behaviour |
| Stronger encryption | Not established |
