# KAI-01 Generation 2 — Trail Bounds (in progress)

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 8, 2026*

Continues Section 9 of `KAI-01 Generation 1 - Design and First Attacks.md`. Code: `kai01_trails.py`, `kai01_xsat.py`, `kai01_wsat.py`, `kai01_split.py` (first session); `kai01_g2sat.py` (activity model, rebuilt), `kai01_g2w.py` (exact box tables, weighted models, linear model), `kai01_g2descent.py` (exact descent), `kai01_g3sat.py` (3-round activity model), `kai01_g3w.py` (3-round weight model with an exact middle box) — December 7–8, run on Nico's computer in the Claude Science VM.

**Status.**
- 2 rounds are finished: the minimum weight is 16, differential and linear, proven.
- 3 rounds (differential): at least 12 active boxes, proven. The best weight known is 32, and the proven bound is at least 24. An exact search is running.

## 0. Correction (December 7, second session)

**The claim "inside the θ kernel no 2-round trail weighs ≤ 23" was wrong, and so was the theorem "2-round minimum = 24" built on it.** The weighted query fixed one active bit at word (0, 0), bit 0, to break symmetry. That is valid when counting active boxes, but not for weights. Box weights depend on position, because ρ rotates each word by its own amount and the Mirror Bridge acts only on odd squares, so moving or rotating a trail changes its weight. Rerun with no symmetry break, the query finds kernel trails of exact weight 20, and the exact descent then finds 16.

Every activity-only result below (active-box counts) is unaffected: there the symmetry break is valid.

## 1. Method

- **Counting:** an r-round trail has r nonlinear layers with r − 1 linear layers between them, as for SHA-3.
- **Exact box weights.** The 18-bit mirror-pair box is two quadratic half-steps. Its differential probability is exactly 2^−(R(dc) + R(dv′)), and its linear correlation is exactly W_bc(av ⊕ bv)·W_av(ac ⊕ bc). Rebuilt Dec 7 and checked again against brute force over all 2^18 inputs: 11 input differences (full output distributions) and 8 input masks (full Walsh spectra by fast Walsh–Hadamard transform), with no mismatches. Minimum weight per active box: 2. Differential weights take every integer from 2 up. Linear weights are even (2, 4, 6, …), and there are 90 weight-2 masks.
- **Activity.** ρ, π and the Mirror Bridge only move bits, so which words are active depends only on D∘θ (differential) or θᵀ∘Dᵀ (linear). Transpose check ⟨Fa, b⟩ = ⟨a, Fᵀb⟩: 200 of 200 random pairs. The SAT models were checked against numpy: differential 6 of 6, linear 4 of 4, 3-round 3 of 3.
- **End-to-end check.** The weight-20 trail (Section 4) was tested on the real 2-round function: 32 hits in 2^25 random pairs, against 32 expected for probability 2^−20. This confirms the box tables, the linear layer and the ρ/π/Mirror Bridge position map together.
- **Solver.** CryptoMiniSat with native XOR constraints. UNSAT means no trail within the bound. An interrupted run is treated as no answer.
- **Symmetry.** Activity queries fix one bit (case A1: bit 0 of dQ[0]; case A2: bit 0 of dP[0]; otherwise bit 0 of x at word (0, 0)). **Weight queries use no symmetry break.**
- **Exact descent** (`kai01_g2descent.py`, `kai01_g3w.py`). Query "lower-bound weight ≤ K". For each solution compute its exact weight E. If E ≤ K, record it and lower K. If E > K, block that trail. UNSAT ends the descent.
- **Exact middle box (3 rounds).** A transition (dv, dc) → (dv′, dc′) of the box is possible exactly when dv′ ⊕ dv ∈ A(dc) and dc′ ⊕ dc ∈ A(dv′), and its weight is then R(dc) + R(dv′). Membership a ∈ A(d) is an exact XOR/AND system with 9 free bits y: aᵢ = eᵢ₊₂ ⊕ eᵢ₊₁eᵢ₊₂ ⊕ eᵢ₊₂yᵢ₊₁ ⊕ eᵢ₊₁yᵢ₊₂, where e = Bd (B reverses the 9 bits). The weight R is counted exactly from its 9-bit table. Checked Dec 8: membership 300 of 300, R counts 40 of 40, bit-position map 144 of 144, box minimum weight 20 of 20.

## 2. Results

### Differential, 2 rounds — finished

| Claim | Status | Evidence |
|---|---|---|
| Every 2-round trail has ≥ 8 active boxes | **Proven** | ≤ 7 active UNSAT: 480 s (first session); 384 s (rebuilt model, Dec 7) |
| A trail of exact weight 16 (8 boxes × weight 2), inside the θ kernel | **Found** | Explicit trail below |
| **2-round minimum differential weight = 16** | **Proven** | ≥ 8 active boxes × weight ≥ 2 = 16, and 16 is reached |
| Outside the kernel, every trail has ≥ 12 active boxes (weight ≥ 24) | **Proven** | Case B: solver. A2: hand proof + solver (28 s). A1: hand proof; A1c also by solver (429 s) |
| Weight-20 rectangle trail confirmed on the real function | **Confirmed** | 32 hits in 2^25 pairs, 32 expected |

So every minimum-weight 2-round differential trail lies inside the θ kernel.

**The weight-16 trail.** Box-1 output difference: the word 100000000100000000 (VOID dimension 9 and VECTOR dimension 9; equal to itself rotated by 9 bits) at thrusters 5 and 7, densities 1 and 7. θ and the density mix leave it unchanged, and after ρ, π and the Mirror Bridge each of the four words costs 2 in the round-2 box. Weight 4·2 + 4·2 = 16, so probability 2^−16.

### Linear, 2 rounds — finished

| Claim | Status | Evidence |
|---|---|---|
| Every linear trail has ≥ 8 active boxes | **Proven** | ≤ 7 active UNSAT, 267 s |
| Linear trails of exact weight 16 exist (inside the kernel) | **Found** | Exact descent: 20 → 16, then UNSAT at ≤ 15 (86 s) |
| **2-round minimum linear weight = 16** | **Proven** | ≥ 8 active × weight ≥ 2, reached; the descent agrees |
| Outside the kernel, every linear trail has ≥ 12 active boxes | **Proven** | A1, A2 by hand (Section 3); case B UNSAT at ≤ 11, 78 s |

### Differential, 3 rounds — in progress (December 8)

| Claim | Status | Evidence |
|---|---|---|
| Every 3-round trail has ≥ 12 active boxes | **Proven** | ≤ 11 active UNSAT, 3,269 s |
| 12-active activity patterns exist | **Found** | ≤ 15: SAT (4 + 4 + 4); ≤ 19: SAT (4 + 4 + 4) |
| 3-round weight ≥ 24 | **Proven** | 12 active × weight ≥ 2 |
| A 3-round trail of exact weight 32 | **Found** | Invariant-square family, Section 4 |
| 3-round minimum weight | **Between 24 and 32** | Exact descent from 31 with exact middle box, running |

**What the earlier 3-round weight query showed (Dec 8, 07:24).** The first weight query let box 2 take any output, using the best weight for its input. It was SAT at bound 30 (432 s). The trail it found is the square at thrusters {3, 9} × densities {4, 10}, but its chosen box-2 outputs are impossible in the real box. So that query cannot decide 3 rounds, and `kai01_g3w.py` replaces it with an exact middle box. The 12-box activity patterns are not realizable in the same way.

For scale only: Keccak-f[1600], the SHA-3 permutation, has 2- and 3-round minimum differential weights of 8 and 32. It reaches its security from many rounds.

## 3. Hand proof: outside the kernel, ≥ 12 active boxes

**Two facts, computed exactly:**

- **F1.** c ↦ c ⊕ rot(c, 1) ⊕ rot(c, 10) has trivial kernel on 18-bit words, and so does its transpose c ↦ c ⊕ rot(c, −1) ⊕ rot(c, −10). So D (or Dᵀ) sends a constant row c·**1** to a constant row that is never zero.
- **F2.** On one thruster (12 words), D is invertible, and both D and D⁻¹ spread each word to exactly 3 words (D⁻¹: offsets 0, 5, 11). The same holds for Dᵀ, whose inverse is (D⁻¹)ᵀ.

Rows are independent, because D works inside a thruster. Write cost(t) = wt(xₜ) + wt(yₜ), counting active words.

**Row lemma.** If zₜ = xₜ ⊕ f·**1** with f ≠ 0 and w = wt(xₜ), then cost(t) ≥ w + max(12 − 3w, ⌈(12 − w)/3⌉) ≥ 6. A row with f = 0 and w ≥ 1 costs at least 2.

**Differential** (zₜ = xₜ ⊕ dP[t]·**1** ⊕ q, where q = (dQ[k])ₖ is the same in every row):

- **A2** (dQ = 0, dP ≠ 0). If 2 or more rows have dP ≠ 0, the total is ≥ 12. If only one does, each class of P (the even rows and the odd rows, each a 6-cycle) must be zero or nonzero on all 6 rows: a run of nonzero rows that is not the whole cycle makes dP nonzero at both of its ends. So the total is ≥ 6 + 6·2 = 18.
- **A1** (dQ ≠ 0).
  - If q is not constant: an empty row has yₜ = D(dP[t]·**1** ⊕ q) ≠ 0, so every row costs at least 1, and the total is ≥ 12.
  - If dQ ≡ e: a row with dP[t] ≠ e costs at least 6. Otherwise at least 11 rows have dP = e, which needs at least 3 nonzero P rows in each class, so at least 6 rows of x are active, and the total is ≥ 12.

**Linear.** y = θᵀ(Dᵀx), so yₜ = Dᵀxₜ ⊕ eP[t]·**1** ⊕ eQ. By F1, eP[t]·**1** = Dᵀ(fₜ·**1**) and eQ = Dᵀq, so yₜ = Dᵀ(xₜ ⊕ fₜ·**1** ⊕ q). This is the differential shape with Dᵀ in place of D. eP is built from the row parities of u = Dᵀx by the same two-neighbour rule as dP, and those row parities are nonzero exactly where the row parities of x are (by F1). So the A1 and A2 arguments carry over unchanged.

Case B (θ or θᵀ acting as the identity although some parity is nonzero) rests on the solver, for both directions.

## 4. The rectangle family and the invariant square

Four equal words at any two thrusters {t, t′} and densities {k, k+6}, each word equal to itself rotated by 9 bits (one VOID and the matching VECTOR dimension). Every row and column of the grid holds two equal words or none, so all parities are zero and θ does nothing: the family lies in the θ kernel. The density mix XORs in neighbours at +1 (rotated by 1) and +7 (rotated by 10). On these words the two rotations agree, because 10 − 1 = 9, and words six densities apart feed the same position. So the density mix is the identity on this family. Four active boxes in, four out.

Its 2-round weight depends on where it sits, because ρ and the Mirror Bridge treat each square differently: 30 (thrusters 0, 11, dimension 1), 20 (thrusters 10, 11, densities 0, 6, dimension 9; confirmed on the real function), and **16** (thrusters 5, 7, densities 1, 7, dimension 9: the 2-round minimum).

**The invariant square.** When the two thrusters are also 6 apart, the four words sit on a square {a, a+6} × {b, b+6}. π sends (t, k) to (k, t + k), which maps such a square onto the square {b, b+6} × {a+b, a+b+6}. ρ and the Mirror Bridge keep period-9 words period-9. So the whole pattern can repeat every round, provided each box sends its period-9 input to a common period-9 output. Exact dynamic programming over this family (511 words × 36 square positions; 6,647 possible box transitions, at least 4 each) gives the cheapest trail for each round count:

| Rounds | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 10 | 12 | 16 | 20 | 24 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Weight | 16 | 32 | 52 | 80 | 100 | 132 | 176 | 256 | 332 | 484 | 604 | 768 |

After the first two rounds the cost grows by about 32 per round. From 7 rounds on it is above 128, the collision level of a 256-bit hash. So this family alone does not threaten 24 rounds. It is still a structural weakness, and an easy one to remove.

**For generation 3:**
- choose density-mix rotations whose difference is not 9, so the period-9 words no longer pass through unchanged;
- break the square invariance of π, or add something that is not period-9-friendly, such as a round constant or a rotation pattern;
- keep F1 and F2;
- run weight queries with no symmetry break.

## 5. Next

1. 3-round minimum weight: the exact descent from 31 is running (4 threads). UNSAT at 31 proves 32. A lower trail found becomes the new best, and the descent continues.
2. 3-round linear bounds (after the descent frees the cores).
3. Generation 3 linear layer, chosen with the solver in the loop, aiming to raise the 2-round minimum above 16 and remove the invariant square.
