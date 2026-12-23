# Q216D reservoir study, design 1: result

Run 2026-12-21. Design approved by Astra (ChatGPT) on 2026-12-20, built and run by Claude, test secret held by Nicolas B. Quiroz, MD.

- Frozen files: `freeze.json` (engine SHA-256 b9c88e07…, unchanged)
- Test-secret commitment before calibration: d12a07ec…2195 (matched on release)
- Calibration lock: f01f77a2a0dba5183bfc52d7f3d2a6a355ef6834722f1a5b0c761b6a19725215
- Test record: af6e446e3e098d0a2b371569ac7c0f5dcac0f51d1f56a4a68ac17f3fa2a2683f
- 40 seeds, every arm at its locked setting.

**Disclosure.** The first sealed run computed every job and then crashed while summarizing a descriptive baseline. Both Mackey–Glass horizons had locked the same AR order, so the two AR jobs shared one result key. No record was written and no result was seen. The test was rerun once with the same secret, lock and seeds through `run_fixed.py` (SHA-256 9d67fbed…). That wrapper only gives the two AR jobs distinct keys and saves raw results before summarizing. Every frozen file is byte-identical. The design is privately frozen with verified hash commitments; it was not publicly preregistered.

**Correction 1 (found by Astra's audit, 2026-12-21).** The exported file `narma10_full_predictions.json` is wrong for seeds 0, 1 and 2. The driver saved NARMA-10 predictions for the full arm and the consistency-diagnostic arms under a key of seed alone (`driver.py`, prediction capture and export), so a diagnostic arm (`cons4`) overwrote seeds 0–2. The scores in `record.json`, and every decision, are unaffected. Astra regenerated those three seeds with the frozen engine; `narma10_full_predictions_reconstructed.json` (in `astra_audit/`) reproduces all 40 recorded scores within 1e-6. The original file is kept unchanged. Future runs should export the full arm only, or key by arm and seed.

**Correction 2 (capacity measure).** The protocol is inconsistent: its task table (line 64) asks for squared correlations r²(k) and MC40, while FINAL CHANGES item 9 defines capacity as 1 − MSE/variance on test rows, zeroed at or below a 20-target permutation floor. The code follows item 9. The memory curve below is that clipped predictive R² with no floor; MC40 as squared correlations was not computed. The two measures differ, so the squared-correlation version stays unreported until it is computed from saved lag predictions. These numbers describe what a linear ridge readout recovers from the state. They do not show that the information is absent from the state.

## Decisions under the frozen rules (NARMA-10, test NRMSE, lower is better)

| Finding | Result |
|---|---|
| 1. Input-dependent reservoir | **PASS.** Q216D full (0.717) beat fully disconnected (1.045) by 31.4% [95% CI 30.6, 32.2], direct-input baseline (0.952) by 24.6% [23.6, 25.6], and substitute input (0.956) by 25.0% [24.0, 25.9]. |
| 2. Competitive reservoir | **FAIL.** Comparator ESN-360 (0.146): Q216D's error was 4.9 times higher (relative gain −391% [−419, −364]). It also lost to every conventional method, including the scalar reset (0.700; −2.5% [−3.1, −1.9]). |
| 3. Architectural advantage | **FAIL.** The primary contrast failed, so the structural contrasts were not tested; they are shown below as descriptive only. |

## Structural controls (descriptive; positive means Q216D full was better)

| Control | NRMSE | Gain of full over control |
|---|---|---|
| Shuffled mirror pairing (3 matchings) | 0.717 | −0.0% [−0.5, +0.4] |
| Switching off | 0.711 | −0.9% [−1.5, −0.3] |
| Restoration off | 0.738 | +2.8% [+1.8, +3.8] |
| Both off | 0.707 | −1.5% [−2.0, −1.0] |
| Shared boost | 0.699 | −2.6% [−3.2, −2.0] |

The common-draw variant gave the same ordering: full 0.706, switching off 0.715, restoration off 0.734, both off 0.706.

## What a linear readout recovers from the state (capacity as 1 − MSE/variance, item 9; test data, state only)

| Arm | Linear (deg 1) | Quadratic (deg 2) | Cubic (deg 3) | r² of x[t−1] | Effective dimension (participation ratio) |
|---|---|---|---|---|---|
| Q216D full | 0.67 | 0.00 | 0.00 | 0.12 | 77.9 |
| Switching off | 0.81 | 0.01 | 0.00 | 0.15 | 35.6 |
| Restoration off | 0.45 | 0.12 | 0.00 | 0.11 | 74.4 |
| Both off | 0.85 | 0.58 | 0.02 | 0.16 | 26.5 |
| Shared boost | 0.88 | 0.00 | 0.00 | 0.18 | 73.1 |
| Scalar reset | 0.71 | 0.00 | 0.00 | 0.08 | 8.4 |
| ESN-360 | 32.3 | 64.4 | 36.1 | 1.00 | 5.6 |
| ESN-108 | 21.9 | 47.0 | 8.6 | 1.00 | 4.9 |
| Leaky ESN-360 | 10.0 | 14.1 | 4.2 | 0.98 | 3.3 |

Disconnected: 0 in every degree.

## Secondary tasks (descriptive)

- **NARMA-20:** Q216D 0.791, against ESN-360 0.311 and scalar reset 0.772.
- **Mackey–Glass, 1 step:** Q216D 0.098, against linear AR 0.004 and persistence 0.146.
- **Mackey–Glass, 20 steps:** Q216D 0.578, against leaky ESN-360 0.036, linear AR 0.516 and persistence 1.846.
- **Delayed parity accuracy:** Q216D 49.8% (chance), against ESN-360 100%.

## Diagnostics

- **Consistency** of NARMA-10 predictions across engine seeds on the same input: correlation 0.88 to 0.93.
- **Engine logs:** about 13.7% of stabilities sat at the floor and 1.9% of lanes flipped per step. The locked input scale (20) was the largest in the grid.

## What it means

- **The engine does respond to its input.** Its state carries information about the recent input history that neither the clock nor the current input alone provides. That is the one positive finding.
- **A linear readout recovers very little of that input.** The degree-1 capacity total is 0.67, the degree-2 and degree-3 totals are about 0, and the readout explains about 12% of the previous input's variance. For a standard 360-unit echo state network, the same readout recovers about 32 at degree 1, 64 at degree 2 and 36 at degree 3.
- **The Q216D mechanisms did not help.** Mirror pairing made no difference. Turning off pole switching, or both switching and restoration, did slightly better than the full engine, and those versions held the most input information. Spreading the input across lanes did slightly worse than giving every lane the same input. Only restoration helped, by about 3%.
- **On Astra's question** ("what it retains, transforms and destroys"): under this readout, little input history is recoverable after a few steps. That is weak recoverable memory, not proof that the information is destroyed; a nonlinear readout or another measure might recover more. Removing restoration and switching made a little more of it linearly recoverable, but not enough to matter on these tasks.
- **Limits:** one input coupling (per-lane stability drive), one engine version, synthetic tasks, and an input scale at the edge of the grid. A different coupling might behave differently. Any new design must be frozen again and tested on new held-out data.
