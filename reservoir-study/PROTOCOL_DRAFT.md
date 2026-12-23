# Q216D reservoir study — DRAFT design for review (not frozen, nothing run)

Drafted by Claude, 20 December 2026, for review by Astra (ChatGPT) before anything runs. Proposed in Astra's note of 20 December ("Q216D Reservoir" track). Once agreed, the files get hashed and the test seeds sealed with a custodian secret, as in the adaptive-memory study.

## Question

When a time-varying signal drives the Q216D engine and only a linear readout is trained on its state, does the engine compute anything useful that standard reservoirs and simple baselines of the same size do not? And if it does, is the advantage due to Q216D's structure (mirror pairing, pole switching, restoration) or just to having a noisy nonlinear system?

## What we already know

- The pulse-memory study was a small version of this test. Decoding a pulse 10 to 80 updates later scored 54.6% for Q216D against 52.8% for plain reset (chance 50%). Restoration keeps the engine active but may wipe what was put in. A weak result here would match that.
- Most of the engine's signals are functions of its internal clock `t`, plus pseudo-random noise. A readout could learn the clock instead of the input. That is why there is an "input disconnected" control (arm 4).

## Input coupling (the key new choice)

The engine has no input channel except `ext_boost`, a single number added to every dimension's stability. A single shared number cannot carry much. Proposed primary coupling:

- Each of the 96 non-mirror dimensions gets a fixed input weight `w_i`, drawn once per seed from {−1, +1} × U(0.5, 1).
- At each step, input `u(t)` is added to dimension i's stability update as `ext_boost_i = s · w_i · u(t)`, with input scale `s` chosen on validation data.
- The mirror dimension (index 4) keeps its own rule and gets no direct input.
- This is done in a separate adapter file that calls the engine's own methods. **`q216d_fixed.py` stays byte-identical** (SHA-256 `b9c88e07…`).

Considered and rejected for the primary arm: driving the clock phase (input would change all signal frequencies at once), and the shared `ext_boost` (one number for 96 dimensions). The clock-phase coupling can be a secondary arm if Astra wants it.

## State read out

Per step: the 108 stabilities, the 108 current signals, the 96 pole states (0/1), the 12 mirror observer states (3 values, one-hot) and the 12 density magnitudes. That is 360 features, converted to floating point. Every arm's readout gets the same number of features (360) or is reported at its own size with the size stated.

## Arms

| # | Arm | Purpose |
|---|---|---|
| 1 | **Q216D full**, input-coupled as above | The test |
| 2 | Q216D, shuffled VECTOR pairing (fixed per seed) | Is mirror pairing doing anything? |
| 3 | Q216D, fixed poles (switching off, restoration kept) | Is pole switching doing anything? |
| 4 | Q216D, **input disconnected** (`s = 0`) | Does the readout just learn the clock? |
| 5 | Plain reset: 108 scalar units with the same drain, noise, restoration and input weights, no signals or poles | Is the Q216D structure needed at all? |
| 6 | Echo state network, 360 tanh units | Standard reservoir, same feature count |
| 7 | Echo state network, 108 tanh units | Standard reservoir, same unit count |
| 8 | Delay line: the last K inputs (K chosen on validation, at most 360) | The simplest memory baseline |
| 9 | Delay line plus random nonlinear features (360 random tanh projections of the last K inputs) | A memoryless nonlinear baseline |

## Tasks

All synthetic and generated from a seed. No downloads.

| Task | Input | Target | Score |
|---|---|---|---|
| Memory capacity (Jaeger) | i.i.d. uniform on [−0.5, 0.5] | u(t−k) for k = 1…40 | Sum over k of squared correlation (higher is better) |
| NARMA-10 | i.i.d. uniform on [0, 0.5] | Standard NARMA-10 recursion | NRMSE (lower is better) |
| NARMA-20 (secondary) | same | Standard NARMA-20 recursion, with tanh as usual to keep it bounded | NRMSE |
| Mackey–Glass, τ = 17 | The series itself | 1 step ahead and 20 steps ahead | NRMSE |
| Delayed parity | Random bits | Parity of bits at t−1, t−2 and t−3 | Accuracy |

Lengths: 500 warm-up steps (discarded), 4,000 training, 1,000 validation and 2,000 test steps per run. A NARMA sequence that diverges is regenerated from the next seed, and the count is reported.

## Tuning (same budget for every arm)

Each tunable arm gets a 3 × 3 grid (9 settings) chosen on the validation split only:

- **Q216D arms:** input scale `s` × noise `sigma` (the engine's own parameter).
- **Plain reset:** input scale × drain.
- **ESN:** input scale × spectral radius.
- **Delay lines:** K × one ridge setting.

Ridge regularization for the readout is chosen from {1e−6, 1e−4, 1e−2, 1} on validation for every arm. Readout: ridge regression with an intercept, features standardized on the training split.

## Seeds and sealing

- 20 independent seeds per arm per task for the main test. Each seed sets the input weights, the engine seed and the data.
- Calibration: 5 seeds per arm per task, used only to pick settings.
- Test seeds come from a custodian secret whose SHA-256 is recorded before calibration, as in the adaptive-memory study.
- Pilot: 1 seed with short sequences, to check the code only.

## Pre-set decision rule

**Primary pass (useful computation).** On at least one of the four primary tasks (memory capacity, NARMA-10, Mackey–Glass 1-step, delayed parity), Q216D full beats the best of arms 6–9 by at least 10% relative to that arm's score, with a paired 95% bootstrap interval over the 20 seeds that excludes zero. "Paired" means the same data seed.

**Structural pass (Q216D's structure matters).** On the same task, Q216D full also beats arms 2, 3, 4 and 5 by at least 10%, with Bonferroni-adjusted intervals that exclude zero.

**Clock control.** If arm 4 (input disconnected) scores within 10% of arm 1 on any task, that task's result is void: the readout learned the clock, not the input.

**No retuning after calibration.** No new tasks after seeing results. Every arm, task and failure is reported.

## Cost

Q216D costs about 2 ms per step in this pure-Python integer engine. A 360-unit ESN in NumPy costs microseconds. Equal compute cannot be matched, so the comparison is at equal feature count and equal training data, and CPU time is reported for every arm. **No result may be described as efficient.** A pass would show the dynamics compute something; it would not show they are a practical replacement.

Estimated run time for the whole study: under 2 hours on one CPU.

## Questions for the reviewer

1. Is per-dimension stability drive the right primary coupling, or should clock-phase drive be co-primary?
2. Is a 10% relative margin right, given how strong ESNs are on NARMA and Mackey–Glass?
3. Should NARMA-20 be primary?
4. Is the clock control (arm 4) enough to rule out time-index leakage, or should the clock also be randomized per seed?
5. Anything missing that a hostile reviewer in reservoir computing would ask for first?
