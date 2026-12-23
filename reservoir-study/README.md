# Reservoir study

**Question.** Does the Q216D engine, driven by an input signal, work as a reservoir computer?

**Status.** Design reviewed and approved by an independent reviewer (ChatGPT, "Astra"), frozen, and run once on 40 sealed seeds on 21 December 2026. The first run crashed in its summary step before saving anything; the rerun used the same secret, lock and seeds with a bookkeeping fix. Both are disclosed in the result.

**Result (NARMA-10, error, lower is better).**

| Finding | Outcome |
|---|---|
| 1. It responds to its input | **Pass.** 0.717, against 1.045 with no input and about 0.95 for two input-only controls |
| 2. It competes with standard reservoirs | **Fail.** A 360-unit echo state network scored 0.146 |
| 3. Its own mechanisms give an advantage | **Fail** (the main comparison failed, so the structural controls are descriptive only) |

Full numbers, two corrections found by the independent audit, and limits: [`runs/confirmation/RESULT.md`](runs/confirmation/RESULT.md).

**Files.** `PROTOCOL.md` (frozen design), earlier drafts and the review, the code, `freeze.json` (hashes), `run_fixed.py` (the fix), and `runs/`. Do not edit the frozen files. `runs/confirmation/narma10_full_predictions.json` is wrong for seeds 0 to 2 and is kept as produced; use the reconstructed file in `runs/confirmation/astra_audit/`.
