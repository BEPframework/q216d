# Q216D Latent Memory — Readable and Sealed Layers (design note and test plan)

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 8, 2026*

Related: `KAI-01 Generation 1 - Design and First Attacks.md` (Section 9), `KAI-01 Generation 2 - Trail Bounds (in progress).md`, `Q216D Section 6 v2 - Mirror Bridge.md`, `q216d_fixed.py`.

**Status: plan only. Nothing in this note has been run.**

## 1. The idea

"Neuralese" is a language model's internal vector state, which carries its reasoning but cannot be read by people. The proposal has two layers.

- **Readable layer.** A model's hidden states are written into a Q216D Rocket held in a user's thruster memory. The dim-5 mirror (R5/R5) is computed from the other eight dimensions by the pressure rule and serves as an observer readout: a small, fixed place to look at what the stored state means.
- **Sealed layer.** The stored Rocket is serialized exactly and protected: KAI-01 (through `dual_hash`, never weaker than SHA3-256) for integrity and per-user binding, and a vetted cipher (AES-256-GCM) for confidentiality.

**Why two layers.** KAI-01's own tests show that a difference placed on the mirror state (VOID 5 + VECTOR 5) is invisible to a neural distinguisher by round 2. The hash is built to make the state unreadable; the observer seat is meant to make it readable. One Rocket cannot do both jobs at once, so readout happens before sealing, and sealing is the last step before storage.

## 2. Questions the tests must answer

1. Does writing hidden states into the Q216D structure keep their information, compared with a structure-free store of the same size?
2. Does the dim-5 mirror carry more of the meaning than any other slice of the same size? This is the observer-seat claim.
3. Does a user's stored state help the model later for that user, and only that user?
4. After sealing, does the stored state leak nothing to a neural reader, and is any change detected?

Each question has a structure-free control. **If Q216D does not beat its control, the result is reported as a negative result.**

## 3. Setup

- **Model.** A small open model (about 0.5B parameters), frozen. Hidden states h are taken from one middle layer and one late layer.
- **Encoding into a Rocket.** A fixed, seeded orthogonal projection maps h to the 12 thrusters × 12 densities × 8 non-mirror dimensions × 2 poles. Dimension 5 is then computed by the pressure rule (θ ≈ 0.22, φ ≈ 0.58, φ_low ≈ 0.16) exactly as in the engine code, giving the full 2,592-value Rocket.
- **Two variants.** F (free): VOID and VECTOR are independent. S (strict): VECTOR is the inverse of its mirror VOID partner, so half the values are determined. Running both tests whether the inverse symmetry costs information or helps.
- **Controls.** C1: the same projection into 2,592 values with no Q216D structure and no pressure rule. C2: a random 288-value slice (the size of the dim-5 slice).
- **Data.** Synthetic users, each with private facts and preferences, followed by later questions about them. Synthetic users keep the data free of real personal information and make the right answer known.
- **Runs.** 5 seeds each, with paired comparisons. Thresholds are fixed before any run (Section 6).
- **Where it runs.** Part A needs a GPU: Colab or Kaggle, as in KAI-01 Section 9. Part B runs on Nico's computer in the Claude Science VM. Test vectors are checked on two machines.

## 4. Part A — the readable layer

**A1. Information kept.** Reconstruct h from the Rocket with a linear decoder. Report variance explained (R²) for F, S and C1. Also check the downstream cost: patch the reconstructed h back into the model and measure the change in next-token loss.

**A2. Observer seat.** Train linear probes to predict (a) the model's next answer token and (b) whether its answer will be correct, from four inputs: the dim-5 slice, C2 random slices (100 draws), the full Rocket, and raw h.
The claim holds only if the dim-5 slice beats the 95th percentile of the random slices. A plain projection spreads information evenly, so any advantage must come from the pressure rule.

**A3. Persistence.** Session 1: the model reads a user's facts, and the Rocket is stored. Session 2: the stored state is decoded and injected as a short soft prefix, and the model answers questions about that user. Compare five conditions:
no memory; raw-h memory; C1 memory; Q216D memory (F and S); and text memory of the same byte size. Report accuracy and the bytes stored per user.

**A4. Isolation.** Inject user A's Rocket when answering for user B. Accuracy on B's questions must not rise above no memory, and A's facts must not appear in B's answers. Report the leak rate.

## 5. Part B — the sealed layer

**B1. Exact serialization.** Floating-point values differ between machines, so the Rocket is stored in fixed point (`q216d_fixed.py`). Check that the same input gives byte-identical serialized states and identical `dual_hash` digests on two machines.

**B2. Integrity.** Flip every single bit of a serialized state and 10⁶ random multi-bit changes. Every change must change the digest. This check is nearly certain to pass for any sound hash; its value is end-to-end, confirming the pipeline hashes what it stores.

**B3. Per-user binding.** Build a keyed mode: absorb a per-user key, then the state. Check that user A's key never verifies user B's state, and run HMAC-SHA3-256 alongside as the reference. The keyed mode is a new construction with no security analysis, so it must be marked experimental like KAI-01 itself.

**B4. Leakage to a neural reader.** Reuse the A2 probes and the Section 9 distinguisher, trained on the sealed output instead of the Rocket, at 1, 2, 3, 4 and 24 rounds. Expected: readable at 1–2 rounds (the known θ-kernel weakness), at chance from round 3. This links the two halves directly. The same probe that reads the observer seat must fail on the sealed state.

**Confidentiality** is not tested on KAI-01. Stored states are encrypted with AES-256-GCM, and KAI-01 makes no confidentiality claim.

## 6. Thresholds, set before running

| Test | Q216D counts as better if |
|---|---|
| A1 | R² of F or S within 0.01 of C1, or above it (structure costs nothing); above C1 by more than 0.02 to claim a gain |
| A2 | dim-5 probe above the 95th percentile of 100 random 288-value slices, on 4 of 5 seeds |
| A3 | Q216D memory beats C1 memory and same-size text memory, paired test p < 0.01 across seeds |
| A4 | leak rate not above the no-memory rate, within sampling error |
| B1–B2 | 100% agreement; 100% of changes detected |
| B3 | no cross-user verification in 10⁶ trials |
| B4 | probes within 2σ of chance at round 3 and at 24 rounds |

## 7. Order of work

1. B1 and B2 first. They are cheap, run on the existing code, and every later stored state depends on them.
2. A1 and A2, one model and one layer, to decide whether the observer seat holds up before building anything bigger.
3. A3 and A4 only if A2 passes.
4. B3 and B4, after the KAI-01 generation 3 fixes (invariant square, θ kernel), so the leakage test runs on the version that would be used.

## 8. What these tests would not show

- Results on one small model and synthetic users may not carry over to large models or real use.
- A2 tests one readout rule. A negative result rules out this rule, not every possible observer seat.
- Passing B1–B4 does not make KAI-01 or its keyed mode secure. Only outside cryptanalysis can support that.
