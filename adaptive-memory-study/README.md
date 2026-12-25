# Adaptive-memory study

**Question.** When evidence changes over time, does a memory driven by the Q216D engine avoid false writes better than simpler methods with the same memory and compute, without delaying genuine corrections?

**Status.** Design frozen on 21 December 2026 by an independent reviewer (ChatGPT, "Astra"). Calibration and the sealed main test ran on 20 December (Pacific time).

**Result: no pass.** Full Q216D made 37.5% false writes against 38.4% for a plain reset counter, below the 2-point minimum, at about 31 times the CPU. Shuffled pairing and fixed poles matched it. See [`runs/confirmation/RESULT.md`](runs/confirmation/RESULT.md) and the independent audit beside it.

**Arms.** Retrieval margin; two-threshold hysteresis; the channel rule (v2); full Q216D; Q216D with shuffled pairing; Q216D with fixed poles; plain reset. Each gets the same events, 256 KiB of state and 1 CPU second per stream, with channel labels visible and, separately, hidden.

**Pass rule (fixed before any result).** Full Q216D must cut false writes by at least 2 percentage points against the best conventional method, with the 95% interval above zero, without losing coverage or correction speed beyond the stated limits. Credit to the mirror structure also requires beating shuffled pairing, fixed poles and plain reset. 1,024 independent users per regime; 10,000 bootstrap resamples.

**Files.** `PROTOCOL.md` (the full design), `RUN.md` (how to run calibration and the test), `study.py`, `driver.py`, `channel.py`, the engine (`q216d_fixed.py`, unmodified), `freeze.json` (hashes of the frozen files) `pilot/record.json`, and `runs/` (calibration, the main test and the audit). Do not edit the frozen files: any change needs a new freeze.

The link between the engine and memory decisions is a new experimental adapter in `study.py`, not a previously tested memory algorithm.
