# Q216D reservoir study — frozen protocol (design 1)

Claude, 20 December 2026. v3 incorporates Astra's full review ("Q216D reservoir review | Before the freeze"). The numbered sections A–G below follow Astra's confirmatory contract. Implementation choices follow the review's "issues to resolve" list. Anything not settled here is listed in section H for a final yes or no.

Engine: `q216d_fixed.py`, SHA-256 `b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b`, unchanged. All coupling, ablations and controls live in a separate `adapter.py`.

## Three findings, reported separately

1. **Input-dependent reservoir.** Q216D full beats its disconnected and substitute-input controls on NARMA-10 (the rule in E).
2. **Competitive reservoir.** On NARMA-10, Q216D full against the calibration-selected strongest conventional method, with every matched contrast reported.
3. **Architectural advantage.** Q216D full beats every conventional method *and* its structural controls (rule in D). Tested only if finding 3's primary contrast succeeds.

Losing to a delay line can coexist with finding 1. Each finding stands on its own.

## A. Primary task: NARMA-10

- Raw input `u[t]` i.i.d. uniform on [0, 0.5].
- Target: `y[t+1] = 0.3·y[t] + 0.05·y[t]·Σ_{j=0..9} y[t−j] + 1.5·u[t−9]·u[t] + 0.1`, with zero prehistory.
- The state after consuming `u[t]` predicts `y[t+1]`.
- Every method receives the same transformed input `x[t] = 4·u[t] − 1`, in [−1, 1]. Nothing ever feeds back `y`.
- Validity: a target trajectory is rejected only if `|y|` exceeds 10. The retry counter is domain-separated (`seed ‖ "narma-retry" ‖ k`), every arm gets the identical replacement series, and every rejection is logged. A model that diverges or produces non-finite output scores as a failure, not a rejection.
- Lengths: 500 warm-up steps (discarded), 5,000 training and 2,000 test steps. On test seeds, the 1,000 steps that were validation during calibration become extra training for every method.

## B. Score and tuning

- `NRMSE = sqrt( Σ (pred − target)² / Σ (target − mean(test target))² )` over the same test rows for every method. The test mean is used only in scoring.
- Calibration uses 5 seeds of its own (500 warm-up, 4,000 training, 1,000 validation). All hyperparameters, including ridge strength, are chosen there and then locked.
- On each test seed, a new readout is trained on that seed's 5,000 training steps with the locked settings. Nothing is tuned on test seeds.

## C. Effect size

- Relative improvement = `1 − mean_seeds(NRMSE_full) / mean_seeds(NRMSE_comparator)`, recomputed inside each of 10,000 paired seed-bootstrap resamples.
- **"Positive effect with an observed gain of at least 10%"** requires a point estimate ≥ 0.10 and a two-sided 95% lower bound > 0.
- **"Gain of at least 10% with confidence"** requires the lower bound > 0.10. The report states which of the two claims, if either, is met.
- 10% is a stringent design choice, not a literature standard.

## D. Comparators and multiplicity

- The strongest conventional comparator is chosen on calibration from: ESN, leaky ESN, delay line, nonlinear delay line, scalar reset, shared-boost Q216D (secondary). It is fixed before the test.
- To claim a win against *every* rival, all matched contrasts are reported and all must be won, with Holm adjustment across them.
- Structural contrasts (shuffled pairing, switching off, restoration off, both off) are tested only after the primary contrast succeeds, with simultaneous (Bonferroni) intervals.
- Only NARMA-10 is confirmatory. No other task can produce a "win."

## E. Interpretation conditions (not wins in themselves)

- **Disconnected** (s = 0) and **substitute input** (an independent series with the same distribution drives the engine; the readout is trained on the real target) must both be beaten by Q216D full with point gain ≥ 10% and lower bound > 0 for finding 1.
- A near-tie with the disconnected control is reported. It fails to show input dependence, but it does not prove clock learning.
- Clock start (`phase_offset`) is drawn per seed and matched across arms within a seed.

## F. Seeds and precision

- Main test: 20 paired seeds, a proposal. Rough planning: 20 pairs give 80% power at two-sided 5% for a shift of about 0.63 paired standard deviations, so a 0.10 gain needs a paired SD of about 0.16 baseline units or less.
- **Pre-committed precision rule:** after calibration, estimate the paired SD of NRMSE between Q216D full and the selected comparator from the 5 calibration seeds, then set n = min(40, max(20, ⌈(2.8 × SD / 0.10)²⌉)). That n is recorded in the calibration lock before the test secret is released.
- Test seeds are derived from a custodian secret committed by SHA-256 before calibration, as in the adaptive-memory study. Seed-level results are published.

## G. Secondary and diagnostic tasks (descriptive only)

| Task | Role | Exact definition |
|---|---|---|
| NARMA-20 | Secondary | `y[t+1] = tanh(0.3·y[t] + 0.05·y[t]·Σ_{j=0..19} y[t−j] + 1.5·u[t−19]·u[t] + 0.01)`; same input series as NARMA-10 |
| Mackey–Glass, h = 20 | Secondary | `dx/dt = 0.2·x(t−17) / (1 + x(t−17)^10) − 0.1·x(t)`; RK4, dt = 0.1, sampled every 1.0; history x(s) = 1.2 + U(−0.1, 0.1) drawn per seed; first 1,000 samples discarded. Input is the observed x[t], rescaled to [−1, 1] using training min/max. Direct forecast of x[t+h]. The last h rows of every split are purged so no label crosses a boundary. Baselines: persistence, and a linear autoregression with order chosen on calibration from {5, 10, 20}. |
| Mackey–Glass, h = 1 | Diagnostic | as above |
| Delayed parity | Secondary | Bits b ∈ {0, 1}, fed as 2b − 1; target parity(b[t−1], b[t−2], b[t−3]) coded ±1; decision at 0; chance 50%; report accuracy and the percentage-point difference |
| Memory capacity | Characterization | Same uniform input; r²(k) for k = 1…40; report the full lag curve, MC40 (ceiling 40) and a permuted-target floor |
| Lag-product oracle | Pipeline check | A readout given u[t]·u[t−9] directly must solve the product term in NARMA-10 |

## Implementation

**Input coupling.** 96 ordinary lanes, each with a fixed weight `w_i` per seed from {−1, +1} × U(0.5, 1). Per step, `ext_boost_i = s · w_i · x[t]`, so the stability increment is `0.005 · s · w_i · x[t]`. The observer gets no direct input.

- Calibration grid: s ∈ {1, 5, 20} (peak gains 0.005, 0.025, 0.10) × noise sigma ∈ {0, 0.03, 0.12}.
- Logged per run: actual increments, clipping at the stability bounds, flip rate and saturation by density.
- Secondary arm: the native shared boost (one value for all lanes). Clock-phase drive is exploratory only.
- Signed boosts mean the earlier flip-separation proof, which assumed a nonnegative boost, does not automatically carry over. The report says so.

**Fidelity to v3 order.** The adapter reproduces the engine's update order (lines 230–253 and 293–317): the signal is computed under the old label, then stability, then the flip decision. Observer timing is preserved. Before any pilot, two adapter tests must pass bit for bit against the native engine, including the random-generator state:

- zero weights must equal `Thruster.update(0)`;
- equal weights w must equal `Thruster.update(w)`.

The conditional flip draw (line 250) means equal seeds do not keep noise aligned across arms. For mechanism attribution, a separate **common-draw** variant takes every random number from a table indexed by (time, density, lane, role). It changes the random stream, and this is disclosed. It runs on 5 seeds, NARMA-10 only. At sigma 0, flips can still be random.

**2 × 2 ablation.**

- *Switching off:* at the flip decision, restoration (+0.55) is applied but the pole and its contribution label stay unchanged.
- *Restoration off:* the pole flips but no restoration is added.
- *Both off:* neither happens.

**Shuffled pairing.** A random perfect matching of the 8 noncentral lanes into reciprocal pairs, keeping the central self-pair and excluding the original matching. Three matchings per seed, averaged within seed; they are not extra seeds.

**Scalar reset.** 96 driven scalar units plus 12 observer units, each the mean of its density's 8 lanes. Recurrence: `s ← clip(s − c + noise + 0.005·s_in·w_i·x[t] + recovery)`, using the engine's recovery term and stability bounds, a constant drain `c` chosen on calibration from {0.01, 0.03, 0.055}, and the same threshold, flip probability and +0.55 reset law. It has no signals and no poles.

**Features.** 108 stabilities, 108 signals, 96 pole states, 12 observer one-hots (36), 12 density magnitudes: 360. After centering, the one-hots impose 12 exact dependencies, so rank is at most 348.

- Zero-variance columns (on training data) are dropped.
- Report training rank, the singular spectrum, effective rank (participation ratio), the fraction of constant columns, and a stability-only readout.
- Comparisons are reported at equal readout width (360) and at equal unit count (108) separately.
- Every method's readout gets the same direct input `x[t]` as an extra column. Results without that skip are also reported.

**Conventional arms, frozen specifications.** At most 9 configurations each, then the 4 common ridge values {1e−6, 1e−4, 1e−2, 1} with an unpenalized intercept. Features are cached across ridge fits and horizons, and every distinct fit and its elapsed time is reported.

- **ESN (360 and 108 units):** 10% connectivity, nonzero weights N(0, 1) rescaled to spectral radius ρ ∈ {0.5, 0.9, 1.1}, input weights U(−a, a) with a ∈ {0.1, 0.5, 1.0}, bias U(−0.2, 0.2), tanh, leak 1.0.
- **Leaky ESN:** the same grid with leak 0.3.
- **Delay line:** K ∈ {5, 10, 20, 40, 80}, 5 configurations, not padded.
- **Nonlinear delay line:** K ∈ {10, 20, 40} × projection scale ∈ {0.1, 0.5, 1.0}, 360 tanh projections with weights N(0, scale²/K) and bias U(−0.5, 0.5).

**Input-dependence checks (diagnostic, 5 seeds).**

- *Washout:* the same input from 5 different starting states at identical clock and draws.
- *Reproducibility:* the same input while varying noise and phase.
- *Separation:* two different inputs at common clock and noise.

**Run time.** Measured throughput before scheduling: 2.1 ms per engine update.

- Calibration: 135 short runs (5,500 steps) of Q216D full only, about 26 minutes.
- Main test: 3 input families × n seeds × 10 Q216D runs (full, 3 shuffled matchings, the 3 ablations, disconnected, substitute, shared boost) × 7,500 steps. At n = 20, about 2.6 CPU hours.
- Diagnostics and the common-draw variant: about 20 minutes.
- Total about 3.5 CPU hours, about 1.8 hours on 2 cores, rising with n. Disconnected controls are run once per seed, not per setting.

## Before any pilot

Freeze these files with SHA-256 hashes: `PROTOCOL.md`, `adapter.py`, `tasks.py`, `baselines.py`, `analysis.py`, `driver.py`, the adapter tests and the engine. The freeze records the primary endpoint, every hyperparameter value, the stream splits, the seed derivation, the failed-run policy and the interpretation rules.

The pilot (1 seed, short series) checks execution and leakage only. No task is dropped because its results are inconvenient. Any redesign after seeing comparative results needs a new freeze and new held-out data.

## H. For a final yes or no

1. The structural controls reuse Q216D full's calibrated (s, sigma). Each control then differs by one mechanism, but none is separately optimized. Accept?
2. The precision rule in F (n between 20 and 40), set from calibration variance before the test. Accept?
3. Scalar reset as defined, with drain from {0.01, 0.03, 0.055}. Accept?

References: Dambre et al. 2012, Information Processing Capacity of Dynamical Systems, https://doi.org/10.1038/srep00514; Reservoir Computing Benchmarks review, https://arxiv.org/abs/2405.06561 (both as cited in Astra's review; not re-checked here).


---

# FINAL CHANGES, approved by Astra on 20 December 2026 (these override anything above)

1. **Test seeds: fixed at 40.** The precision formula is computed on calibration and recorded, but it does not change n: `n_formula = min(40, max(20, ⌈(2.8·SD(E_C − E_Q) / (0.10·mean(E_C)))²⌉))`, with E_C the comparator's and E_Q Q216D full's calibration NRMSE.
2. **Input dependence (finding 1)** requires Q216D full to beat all three of these, each with an observed gain of at least 10% and a 95% lower bound above 0:
   - **fully disconnected**: no input to the reservoir, readout on internal state only;
   - **direct-input baseline**: no input to the reservoir, readout on internal state plus the current input x[t];
   - **substitute input**: the reservoir is driven by an independent series; the readout gets state plus the real x[t].
3. **Shared boost moved to the structural controls.** These are shuffled pairing (mean of 3 matchings per seed), switching off, restoration off, both off, and shared boost: 5 contrasts, Bonferroni α = 0.05/5. The conventional set is: ESN 360, ESN 108, leaky ESN 360, leaky ESN 108, delay line, nonlinear delay line, scalar reset.
4. **Scalar reset**: input scale and noise sigma equal Q216D full's locked values; drain is chosen on calibration from {0.01, 0.03, 0.055}; noise is `(U − 0.5)·sigma·1.8`; input term is `0.005·s·w_i·x[t]`.
5. **Settings sharing.** All Q216D structural and clock controls use Q216D full's locked (s, sigma) **and its locked ridge values**, so each differs from the full engine in one mechanism only.
6. **Secondary tasks.** Reservoir settings are locked on NARMA-10. Ridge for NARMA-20, Mackey–Glass h = 1 and 20, and parity is chosen per arm on the calibration seeds. Mackey–Glass and parity run for Q216D full, the disconnected control and every conventional arm, plus persistence and linear AR for Mackey–Glass (order from {5, 10, 20}).
7. **Finding 2 (competitive)**: the 95% lower bound of relative improvement against the calibration-selected comparator is above −10%.
8. **Finding 3, "beats every conventional method"**: an observed gain of at least 10% and a gain above 0 against every conventional arm, with Holm-adjusted two-sided bootstrap p-values.
9. **Information-processing capacity (diagnostic only).** Normalized Legendre targets on x ∈ [−1, 1]:
   - degree 1: x[t−k], k = 1…40;
   - degree 2: P2(x[t−k]), k ≤ 10, and x[t−i]·x[t−j], i < j ≤ 10;
   - degree 3: P3(x[t−k]), k ≤ 5; P2(x[t−i])·x[t−j], i ≠ j ≤ 5; and x[t−i]·x[t−j]·x[t−k], i < j < k ≤ 5.

   Capacity is 1 − MSE/variance on test rows, read from state only (no skip), using the arm's NARMA-10 ridge. Capacities at or below the largest capacity of 20 time-permuted targets are set to 0. Reported by degree, with the linear memory curve, for Q216D full, switching off, restoration off, both off, shuffled (first matching), shared, disconnected, the four ESNs and scalar reset.
10. **Other diagnostics:**
    - the common-draw variant (5 seeds; full, switching off, restoration off, both off);
    - consistency, as the mean correlation of NARMA-10 test predictions across 5 engine seeds on the same input (3 seeds);
    - separation, from the full-against-substitute arms at the same engine seed;
    - effective rank, participation ratio and constant-column fraction of training states;
    - a stability-only readout;
    - engine logs: flip rate, fraction of stabilities at floor and at ceiling, and peak input increment.
11. **Readout features.** Q216D arms: 360 state values plus x[t] (the primary), and state only (reported). Zero-variance columns on training rows are dropped. Conventional arms: their state plus x[t].
12. **Pilot**: 1 seed, 100 warm-up, 400 training and 200 evaluated steps, running the whole pipeline. It is for execution and leakage checks only, and no setting is changed because of its scores.
13. **Files frozen** (SHA-256 in `freeze.json`): PROTOCOL.md, adapter.py, tasks.py, reservoirs.py, analysis.py, driver.py, test_adapter.py, q216d_fixed.py. The adapter test output is archived alongside them.

**Recorded expectations before any result (Astra, 20 December):**

| Outcome | Expectation |
|---|---|
| Input-dependent computation | plausible |
| Nonlinear temporal processing | plausible |
| Beats scalar reset | open |
| Restoration helps nonlinear computation | open |
| Mirror pairing materially helps | skeptical |
| Beats a tuned ESN by 10% | skeptical |
| Superior efficiency | unlikely with this implementation |
