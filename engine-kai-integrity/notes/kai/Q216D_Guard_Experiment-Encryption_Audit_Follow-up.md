# Q216D Guard Experiment — Follow-up to the Encryption Opportunity Audit

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 6, 2026*

Script: `q216d_guard_experiment.py` (needs `q216d_fixed.py` and `cryptography` ≥ 42). Seed 20261206, 8 engine traces × 600 frames (engine v3), 2,000 trials per scenario unless noted. Run once in the Claude workspace; not yet reproduced on a second machine.

## 1. Result in one paragraph

Against an attacker on the network, a Q216D guard adds nothing to a complete authenticated-encryption baseline: the baseline already refused every replayed, reordered, duplicated, forged, altered, stale-epoch and cross-session record (0 of 2,000 each). The Q216D transition rule does earn something inside the trusted boundary, where the record is authentic but wrong. It was the only check that caught a computation fault (70.9% caught; baseline, CRC and pairing caught 0%) and a key-holding forger rewriting poles in one frame (100% caught). VOID/VECTOR pairing by itself was beaten by a 4-byte CRC. None of this is a new encryption primitive. It is a fault-evidence and tamper-evidence layer over standard primitives.

## 2. Corrections and additions to the December 6 audit

| Audit statement | Status |
|---|---|
| Hash numbers (20,000 / 4,070 distinct, 32 / 12 active bits, swap collisions, 2.0375 / 2.03 bits) | Reproduced exactly by rerunning `verify_actual_hash.py` |
| "Attribution error in the benchmark" | Incomplete. The benchmark's XOR-with-position formula is Definition 7.1 of the Q216D Mathematical Formalization, word for word. The formalization and Engine Core v2 disagree with each other. The shifted line in the HTML was not available here and is taken from the audit. |
| Shifted formula "has exact collisions" | Stronger: it can be forged to any chosen 32-bit value. Editing 3 samples of a 60-sample history hit a random target 2,000 / 2,000 times; appending samples to an untouched history also 2,000 / 2,000. Largest forged sample 4.094. The formula is linear over XOR. |
| State-bound crypto prototype not inspected | Still not inspected. Separately, this project already holds a later layer the audit did not see: `q216d_crypto.py` v2.1 (keyed HMAC-SHA3 trajectory chain, AES-256-GCM-SIV sealing, epoch ratchet, rollback counter, hybrid X25519 + ML-KEM-768 link). It retires both v1 formulas. |
| Lorenz and EQ-P reruns | Not rerun here. |

## 3. Design

**Baseline B (in every arm).** AES-256-GCM-SIV; keys per session, direction and epoch (HKDF-SHA3-256); header (version, session, direction, sender, epoch, sequence) bound as associated data; strict sequence counter in rollback-resistant storage; one-way epoch ratchet.

**Guards.**

- **P, pairing (Def. 1.1).** State stored as complement pairs: VOID = 10, VECTOR = 01, MIRROR = 11 for dimension 5 only. Any other code is refused.
- **D, dynamics (Defs. 4.1–4.3, Thm. 4.2).** A pole may change only if its pre-flip stability is below θ = 0.22, and the +0.55 restore must be present. Stability may fall at most 0.163 or rise at most 0.112 per frame. Dimension 5's observer state and stability must equal their deterministic functions of the other eight dimensions.
- **H, history (Section 7 v2.1).** Keyed HMAC-SHA3-256 chain over every accepted frame.
- **C, conventional comparator.** CRC-32 over the stored frame.

The D bounds were derived from the engine constants before any attack was run. No threshold was tuned on attack data.

## 4. Results

Share of attack or faulty records **accepted** (lower is better). In fault rows the figure is the share of all trials in which a changed frame was accepted; faults that left the frame unchanged (3.95% of single-bit faults in the plain encoding) count as not accepted.

| Scenario | B | B+CRC | B+P | B+D | B+H | Full |
|---|---:|---:|---:|---:|---:|---:|
| Network, no key: replay, reorder/skip, duplicate, wrong-key forgery, bit change, stale epoch, cross-session/reflection (7 scenarios) | 0% | 0% | 0% | 0% | 0% | 0% |
| Verifier state rolled back, counter in trusted storage | 0% | 0% | 0% | 0% | 0% | 0% |
| Verifier state rolled back, counter not trusted | 100% | 100% | 100% | 100% | 100% | 100% |
| One stored state bit flips | 96.1% | 0% | 7.5% | 0% | 96.1% | 0% |
| 2–8 stored state bits flip | 99.95% | 0% | 0.15% | 0% | 99.95% | 0% |
| One dimension's stored pole inverts (both pair bits) | 100% | 0% | 100% | 0% | 100% | 0% |
| One bit flips in a stored stability value | 100% | 0% | 100% | 5.6% | 100% | 5.7% |
| Computation fault: illegal flip, all codes recomputed | 100% | 100% | 100% | 29.2% | 100% | 29.2% |
| Tag check skipped, verifier ingests garbage | 100% | 0% | 0% | 0% | 100% | 0% |
| Stolen key: forger rewrites 1–5 poles in one frame | 100% | 100% | 100% | 0% | 100% | 0% |
| Cloned device: clone's first record | 100% | 100% | 100% | 100% | 100% | 100% |
| Cloned device: real device's next record then also accepted (300 trials) | 100% | 100% | 100% | 0% | 0% | 0% |

Honest traffic: 0 of 4,800 legitimate records rejected, baseline and full arm.

Cost (Python reference, not optimized): verification 45 µs median / 78 µs p99 for the baseline, 88 µs / 139 µs for the full arm. Record size 617 bytes baseline, 661 bytes full (+7%). One persistent write per record in every arm. Memory and recovery time were not measured.

Stolen key, adaptive forger who knows rule D (1,000 trials): always succeeds. Frames needed to flip one chosen pole: median 2, 90th percentile 4, maximum 5, against 1 for the baseline; 44% succeed in one frame. All 1,196 attempts to flip earlier than the rule allows were refused.

## 5. Reading the results

1. **No gain on the wire.** Every network attack was already at 0% for the baseline. Q216D state does not replace a trusted counter either: with the counter rolled back, every arm accepted the replay.
2. **Pairing alone is dominated.** It costs 96 extra bits and misses a paired flip by construction. It also missed 7.5% of single-bit faults, all in dimension 5, because MIRROR = 11 makes three of the four codes valid there. A 32-bit CRC caught all stored-bit faults. Its one distinct property: the paired word's Hamming weight stayed within 108–120 across all frames, against 0–72 for the plain word. That is the standard dual-rail property and was not tested against any power or EM measurement.
3. **The dynamics rule is the part with distinct value.** It is the only check that looks at meaning, so it catches what a checksum cannot: a wrong flip produced by a faulted computation, and a pole rewrite by someone holding the key. The 29.2% it missed are flips of dimensions that were already below θ (30.8% of dimension-frames are), which the model itself permits. It is an application-specific state-machine check, and no generic rule was compared against it.
4. **Dimension 5 works as a checksum.** Because its stability is the mean of the other eight (Thm. 4.2), rule D caught 94.4% of single-bit faults in stored stability values.
5. **History gives fork detection.** The baseline merged a clone and the real device silently. H and D both refused the second writer. H is a standard keyed hash chain.
6. **A key-holding attacker is slowed, not stopped.** Median two frames, about 32 ms at the engine's 16 ms step.

## 6. Limits

- Faults are simulated bit flips in Python objects. No hardware, compiler, checker-fault or common-mode fault was tested.
- The computation-fault model is one illegal flip through the full flip path. Other fault shapes may behave differently.
- Rule D does not recompute |Ψ|. A reported |Ψ| that disagrees with the state is not caught.
- Bounds assume no external boost (no thruster links). Linked thrusters need a wider upper bound.
- The crash/restart figure in the result file (2,000 / 2,000 nonce reuse when resuming from a stale counter, 0 with a new epoch per restart) holds by construction and is included only as a reminder of the policy.
- One run, one machine, one seed set. No external cryptographic review.

## 7. Suggested next steps

1. Add rule D and a CRC to `q216d_crypto.py` as an optional `guard` on record acceptance, and drop pairing as a security claim (keep it as the state representation).
2. Decide the dimension-5 encoding. A code with MIRROR at distance two from both poles would restore single-bit detection in the paired word.
3. Extend D to recompute |Ψ| from the reported state and stabilities, which needs no random numbers, and measure the cost.
4. Reproduce on Kaggle with the same seed and compare `guard_results.json`.
5. Inspect the four unread archives before making any statement about them.

No production cryptosystem, security proof, post-quantum advantage, novelty finding or physical attack resistance is claimed.
