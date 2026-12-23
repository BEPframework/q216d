# Q216D reservoir study — DRAFT v2 for review (not frozen, nothing run)

Claude, 20 December 2026. Revises v1 after Astra's review of the same evening. Changes from v1 are marked **[v2]**. Astra's full review file was not received, only its summary; anything in the full file that this draft misses still applies.

## Question

When a time-varying signal drives the Q216D engine and only a linear readout is trained on its state, does the engine compute anything useful, how does it compare with standard reservoirs, and is any advantage due to Q216D's structure?

## Three levels of result [v2]

Each level is reported separately, whatever happens at the others.

1. **Functional reservoir.** On NARMA-10, the driven engine beats both clock controls (arms 7 and 8) by at least 10%, with the 95% interval excluding zero. That shows it extracts information from the input history.
2. **Competitive reservoir.** On NARMA-10, Q216D full scores within 10% of the best conventional method (arms 9–12), using the one-sided 95% bound.
3. **Architectural advantage.** On NARMA-10, Q216D full beats the best conventional method by at least 10%, and beats arms 2–6 by at least 10%, with Bonferroni-adjusted intervals excluding zero.

## Engine facts that shape the design [v2]

In `q216d_fixed.py` (lines 208 and 239–244), outside input enters stability multiplied by `BOOST_K = 0.005`. The noise term is `(random − 0.5) × sigma × 1.8`, up to about 0.108 at the default sigma of 0.12. The stability drain is capped at 0.055. With input scale 1 and inputs in [−0.5, 0.5], the input term is at most 0.0025, roughly 43 times smaller than the noise. The design therefore tunes the input scale and the noise together, and feeds centered, normalized inputs.

The engine file stays byte-identical (SHA-256 `b9c88e07…`). All coupling and ablations are in a separate adapter, which calls the engine's own methods and sets ablation constants only in its own copies.

## Input coupling

- Inputs are centered and scaled to unit variance on the training split.
- Each of the 96 non-mirror dimensions gets a fixed weight `w_i` per seed, drawn from {−1, +1} × U(0.5, 1).
- Per step, `ext_boost_i = s · w_i · u(t)`, so the input term in stability is `0.005 · s · w_i · u(t)`.
- The mirror dimension gets no direct input.
- Clock-phase drive is an **exploratory** arm only, outside every decision.

## Calibration grid for the Q216D arms [v2]

Input scale `s` ∈ {1, 5, 20} × noise sigma ∈ {0, 0.03, 0.12}, giving 9 settings. **Only arm 1 (Q216D full) is tuned.** Arms 2–8 reuse arm 1's chosen setting, so each control differs from the full engine in exactly one mechanism. Conventional arms get their own 3 × 3 grids. This choice is flagged for the reviewer: it isolates mechanisms, but the controls are not separately optimized.

## Arms

| # | Arm | Pole switching | Restoration | Input |
|---|---|---|---|---|
| 1 | **Q216D full** | on | on | driven |
| 2 | Shuffled VECTOR pairing (fixed per seed) | on | on | driven |
| 3 | **[v2]** Switching off, restoration on | off | on | driven |
| 4 | **[v2]** Switching on, restoration off (`DELTA_RESTORE = 0` in the adapter) | on | off | driven |
| 5 | **[v2]** Switching off, restoration off | off | off | driven |
| 6 | Plain reset: 108 scalar units with the same drain, noise, restoration and input weights, but no signals or poles | — | on | driven |
| 7 | Input disconnected (`s = 0`) | on | on | none |
| 8 | **[v2]** Unrelated input: the engine is driven by an independent signal with the same statistics; the readout is trained on the real target | on | on | wrong |
| 9 | Echo state network, 360 tanh units | | | |
| 10 | Echo state network, 108 tanh units | | | |
| 11 | Delay line: the last K inputs | | | |
| 12 | Delay line plus 360 random nonlinear features | | | |

**[v2]** For every Q216D arm, the clock start (`phase_offset`) is randomized per seed, uniform over one full period of the slowest density.

## Tasks and roles [v2]

| Benchmark | Role | Input family |
|---|---|---|
| **NARMA-10** | **Single primary test** | i.i.d. uniform [0, 0.5], centered before driving |
| NARMA-20 | Secondary (long memory) | same input series |
| Mackey–Glass, τ = 17, 20 steps ahead | Secondary (forecasting) | Mackey–Glass series |
| Mackey–Glass, 1 step ahead | Diagnostic | same |
| Delayed parity of bits t−1, t−2, t−3 | Secondary (nonlinear interaction) | random bits |
| Memory capacity, k = 1…40 | **Characterization only, outside every decision** (a delay line reaches its ceiling of 40) | i.i.d. uniform |

**Frozen equations.**

- NARMA-10: `y(t+1) = 0.3 y(t) + 0.05 y(t) Σ_{i=0..9} y(t−i) + 1.5 u(t−9) u(t) + 0.1`.
- NARMA-20: `y(t+1) = tanh(0.3 y(t) + 0.05 y(t) Σ_{i=0..19} y(t−i) + 1.5 u(t−19) u(t) + 0.01)`.
- Mackey–Glass: `dx/dt = 0.2 x(t−17) / (1 + x(t−17)^10) − 0.1 x(t)`, integrated by RK4 at dt = 0.1, sampled every 1.0, with the first 1,000 samples discarded.

A NARMA series that leaves [−10, 10] is discarded and regenerated from the next sub-seed. Every discard is counted and reported.

Uniform-input tasks share one input series per seed (NARMA-10, NARMA-20 and memory capacity are separate readouts on the same run). That leaves three input families per seed.

Lengths: 500 warm-up, 4,000 train, 1,000 validation and 2,000 test steps.

## Readout

Ridge regression with an intercept, features standardized on the training split, ridge strength from {1e−6, 1e−4, 1e−2, 1} chosen on validation. Primary score: NRMSE (root mean squared error divided by the target's standard deviation) on the test steps.

## Diagnostics, reported for every Q216D arm and the ESNs [v2]

- **Effective dimensionality:** participation ratio of the centered state covariance, and numerical rank (singular values above 1e−10 of the largest). The 12 one-hot observer blocks give 12 known exact dependencies after centering, so the expected rank is at most 348.
- **Input sensitivity:** the fraction of state variance explained by the last 10 inputs, compared with the disconnected arm.
- **Memory decay:** the memory-capacity curve, r²(k) for k = 1…40.
- **Nonlinear capacity:** readout r² on products u(t−i)·u(t−j) for i, j ≤ 5, and on u(t−i)² (a short information-processing-capacity scan).
- **Reproducibility:** the same input from 5 different engine seeds; report the mean pairwise correlation of the readout outputs (consistency).

## Seeds, sealing and statistics

- Calibration: 5 seeds. Main test: 20 seeds per arm and input family, from a custodian secret committed by SHA-256 before calibration.
- Paired comparisons share the data seed. 95% intervals use 10,000 paired bootstrap resamples over seeds. Structural contrasts (arm 1 against arms 2–6) are Bonferroni-adjusted by 5.
- Only NARMA-10 enters the three-level decision. Every other result is reported descriptively.

## Run time [v2, recomputed]

A Q216D run is 7,500 steps at about 2.1 ms per step (measured), so about 16 seconds.

| Phase | Runs | Time |
|---|---|---|
| Calibration | 9 settings × 5 seeds × 3 families × arm 1 only = 135 runs | about 36 min |
| Main test | 7 driven Q216D arms (1–6 and 8) + arm 7, so 8 arms × 20 seeds × 3 families = 480 runs | about 2.1 h |

Plain reset and the conventional arms add minutes. Diagnostics add about 10%. **Total about 3 CPU hours**, about 1.5 hours of wall time on 2 cores. Astra's 5.42-hour figure assumed every arm tuned over the full grid; tuning only arm 1 is what cuts it.

## Remaining questions for the reviewer

1. Is tuning only arm 1 and sharing its setting with arms 2–8 acceptable, or must each control get its own grid (about +4 hours)?
2. Is the unrelated-input control (arm 8) the version you meant?
3. Is the nonlinear-capacity scan enough, or do you want a full information-processing-capacity analysis?
