# Q216D Fault Detection: Cost Study, and the KAI v3 Replay Fix

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Code: `q216d_cost_study.py` (needs `q216d_fixed.py` and `q216d_guard_experiment.py`), `q216d_kai3r.py` and `q216d_kai3r_tests.py` (need `q216d_kai3.py`, `q216d_kai2.py`). Run in the Claude cloud workspace. Follows the comparison Oren ran on December 14 with the KAI v3 engine; Part 3 records the independent reproduction.

## Part 1 — Is the dynamics check cheaper than recomputing?

**Setup.** Engine v3 (`q216d_fixed.py`), 8 seeds × 300 steps = 2,400 checkpoints. In each trial one step is corrupted, and any check code is produced by the same faulty computation. 1,000 harmful trials per fault; 1,200 honest steps for false alarms.

| Detector | What it does |
|---|---|
| CRC | CRC-32 of the output, computed from the corrupted output (reference: cannot work) |
| D | Q216D dynamics rule (Defs. 4.1–4.3) against the trusted previous state |
| D+M | D plus a **motion rule**: an honest step always moves at least one stability value, so a state whose 108 stabilities all equal the previous ones is rejected |
| RE | Independent recomputation from the trusted previous engine state |

**Detection (% of harmful trials caught)**

| Fault | CRC | D | D+M | RE |
|---|---:|---:|---:|---:|
| Step ran with noise off | 0 | 0 | 0 | 100 |
| Generator state corrupted (wrong seed) | 0 | 0 | 0 | 100 |
| One illegal pole flip | 0 | 67.3 | 67.3 | 100 |
| Stale output (step did not run) | 0 | 15.5 | **100** | 100 |
| Wrong dimension-5 observer | 0 | 100 | 100 | 100 |
| Both executions share the wrong seed | 0 | 0 | 0 | 0 |
| **False alarms** on honest steps | 0 / 1,200 | 0 / 1,200 | 0 / 1,200 | 0 / 1,200 |

**Cost (median time per check, Python reference)**

| | Microseconds | Relative to one engine step with copy |
|---|---:|---:|
| One engine step, **including a deep copy** of the engine | 2,782 | 1 |
| CRC | 21 | 0.007 |
| D | 49 | 0.018 |
| D+M | 46 | 0.017 |
| RE (copy + step + compare) | 2,790 | 1.00 |

**Correction (December 14):** the engine-step timing above includes copying the engine. A bare step takes about 1,550–1,670 µs (Part 3), so D+M is about 25–35 times cheaper than a bare recomputation (not 57), and adds about 3–4% to each step.

State a checker keeps: D and D+M need the previous poles, observers and stabilities (108 trits + 108 stabilities, about 5.5 kbit). RE needs the whole previous engine state, including generator state, clock, signals and density sums.

**Reading.**
- **D+M costs a few percent of a step.** It catches every observer fault and every stale output, and two thirds of illegal pole flips, with no false alarms. The motion rule closes the stale-output gap at no extra cost: 15.5% → 100%. It catches an immediately repeated state only; general freshness still needs a counter or timestamp.
- **What a legality check cannot see:** a step run with the wrong randomness or without noise still produces a *legal* state, so D and D+M catch none of these. Only recomputation does. Part 3 explains why Oren's first results differed.
- **Common-mode faults defeat everything**, recomputation included. Only an independently written implementation helps there.
- **Sampling recomputation is for persistent faults only.** Recomputing 1 step in 20 adds about 5%. It selects any single bad step with probability 5%, so it is useless against a one-off fault. For a fault that persists and stays detectable, the chance of catching it within 20 steps is 1 − 0.95²⁰ ≈ 64% (mean wait 20 steps). It also needs a trusted checkpoint that the fault has not already contaminated. *(Correction suggested by Oren; the earlier wording said only "about 20 steps on average".)*

## Part 2 — KAI v3: replay of signed messages

**The gap (found by Oren, confirmed in the code).** `Pair.sign()` binds the epoch and the event-log root but no per-message number, and `Verifier3` keeps no record of what it accepted. The certificate log protects key history, not individual messages.

**The fix** (`q216d_kai3r.py`, standard practice as in IPsec and TLS):
- Every signed message carries a sequence number. Both devices sign SHA3("KAI3R-seq" ‖ seq ‖ SHA3(message)), so the number cannot be changed.
- The verifier accepts each number once, using a 64-wide window so that some reordering is allowed. The signature is checked before the window moves, so a forged number cannot push it forward.

| Test | Result |
|---|---|
| Old v3: genuine messages accepted | 200 / 200 |
| Old v3: the same messages replayed and accepted again | **200 / 200 (the gap)** |
| v3r: genuine messages in order accepted | 200 / 200 |
| v3r: same messages replayed | **0 / 200** |
| v3r: genuine messages out of order (within 64) accepted | 200 / 200 |
| v3r: each delivered a second time | 0 / 200 |
| v3r: genuine message delayed past the window | refused, 50 / 50 (by design) |
| v3r: sequence number changed in transit | 0 / 200 accepted |
| v3r: forged high number pushes the window forward | 0 / 1 |
| v3r: old-format v3 signature accepted by the new verifier | 0 / 50 |
| v3r: messages from an earlier epoch replayed after rotation (same verifier) | 0 / 20 (was "all" in v3) |
| v3r: new message after rotation accepted | 1 / 1 |

**Limits.**
- **Both sides need durable, rollback-resistant state.** The signer's counter must persist: restoring an old backup would reuse numbers, which the verifier refuses. The verifier's window must persist too: a verifier restarted without its history accepts a duplicate again (shown by Oren, reproduced in Part 3).
- **Old epochs:** a message signed in an earlier epoch but never delivered is accepted under the default policy, and refused only with the current-epoch-only policy.
- **Each verifier keeps its own window**, so a message can still be shown once to each different verifier. Binding the intended recipient and stream into the signed data closes that.
- **Ordering with effects:** record that a message was accepted in the same step that acts on it.

## Part 3 — Independent reproduction of Oren's paired study (December 14)

Oren's package (`Q216D_Paired_Check.zip`: `paired.py`, `replay.py`, `test.py`, FINDINGS) was rerun unchanged in the Claude cloud workspace. Its `q216d_fixed.py`, `q216d_kai3.py` and `q216d_kai2.py` are byte-identical to the project copies (SHA-256 checked).

- **All paired counts reproduced exactly** (8 seeds × 150 steps, 1,200 trials per condition).

| Condition | Binary state changed | Guard alarms | Guard + motion alarms |
|---|---:|---:|---:|
| Noise off for one step, same checkpoint | 888 | 0 | 0 |
| Generator perturbed for one step, same checkpoint | 1,024 | 0 | 0 |
| Separate trajectory with noise off throughout | 1,095 | 1,087 | 1,087 |
| Separate trajectory from another seed | 1,108 | 1,103 | 1,103 |
| Previous frame returned unchanged | 851 | 201 | 1,200 |
| Honest steps (false alarms) | | 0 / 1,200 | 0 / 1,200 |

- **Why the first results differed:** Oren's 99% figures compared a faulty trajectory with an independently maintained healthy one. That is detection after divergence, and it needs the healthy trajectory to be computed, which is recomputation by another name. For a fault in a single step from a shared checkpoint, both harnesses agree: 0%.
- **The guards differ but agree.** Oren's guard predicts which poles cannot flip and what each observer must read; the guard D here also checks stability bounds. Both catch observer faults and frozen states (with the motion rule), and neither catches a legal step run with the wrong randomness.
- **Timing (median µs, this machine / Oren's):** bare step 1,550 / 1,671; repeat step and compare 1,475 / 1,649; copy + repeat + compare 3,061 / 2,839; guard + motion 63 / 72. The check adds about 4% to a step.
- **Replay boundaries reproduced:** duplicate refused, before and after rotation; a new verifier with empty history accepts the same message; an unseen old-epoch message passes the default policy and fails the strict one.

## Next question

Can the VOID/VECTOR duality give an independent check without running the engine twice? A check that never sees the random generator cannot catch a legal step run with the wrong randomness. So the test is whether the VECTOR strand can be computed by a different formula (through the mirror pairing d ↔ 10 − d) that shares little code with the VOID strand, so that a fault in either breaks their agreement, at less than the cost of a second engine.
