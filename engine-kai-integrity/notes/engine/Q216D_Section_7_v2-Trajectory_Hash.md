# Q216D — Section 7 (v2): The Trajectory Hash, Repaired

*Addendum to Q216D Mathematical Formalization · Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026*

This section replaces Section 7 (Definition 7.1, Proposition 7.1, Conjecture 7.2) of the Q216D Mathematical Formalization. The original Definition 7.1 was marked as a starting point that "a production cryptographic implementation would use a formal hash function (SHA-3 or BLAKE3)" for. This version does that, and both the original and repaired constructions were attacked to confirm it.

---

## 7.0 Why v1 was retired

The v1 hash was H_T(t) = XOR over i of ( round(|Ψ(t_i)| · 1000) ⊕ (i mod 28) ), output 32 bits.

Testing (Claude workspace, December 1, 2026) found five independent breaks. None depend on how Ψ is computed; they hold for any sequence of |Ψ| values.

| Attack | Result against v1 |
|---|---|
| Output size | Only 16 of 32 bits ever used (|Ψ| bounded by Theorem 5.1 → each term < 2^16) |
| Brute-force collision | Found after 196 tries (0.008 s) |
| Structural collision | Swapping entries i and i+28 gives the same hash (XOR is order-blind within a residue class mod 28) |
| Forgery (second preimage) | Any target hash matched by appending one ordinary |Ψ| value (XOR is linear and invertible) |
| Avalanche | A 0.001 change flips 1.8 of 32 output bits (ideal ≈ 16) |

Proposition 7.1 (v1) failed as a consequence: two different trajectories collide easily. Conjecture 7.2 (v1) was false: XOR accumulation is not one-way.

---

## 7.1 Definitions

| **Notation** | **Meaning** |
|---|---|
| SHA3 | SHA3-256 (FIPS 202), output 256 bits |
| enc_i | the step encoding for frame i (Definition 7.2) |
| ‖ | byte concatenation |
| u | user identifier (byte string) |
| K_u | user u's master secret, 256 bits, uniformly random |
| i₈ | index i as an unsigned 64-bit big-endian integer |
| m₈ | |Ψ(t_i)| as an IEEE-754 float64, big-endian (finite and ≥ 0; −0.0 normalized to +0.0) |
| s₂₈ | the 216 dimension-state bits σ_d^k(t_i), packed into 28 bytes big-endian (top 8 bits zero) |

**Definition 7.2 — Step encoding.** For frame i with previous chain value h ∈ {0,1}^256:

  enc_i(h) = h ‖ i₈ ‖ m₈ ‖ s₂₈   (fixed length: 32 + 8 + 8 + 28 = 76 bytes)

**Definition 7.3 — Trajectory hash v2 (public).**

  H_0 = SHA3( "Q216D-traj-v2" ‖ u )
  H_{i+1} = SHA3( enc_i(H_i) ),  i = 0, 1, …, n−1
  H_T = H_n

**Definition 7.4 — Keyed trajectory hash v2 (per-user).** Identical to Definition 7.3 with SHA3(x) replaced by HMAC-SHA3-256(K_u, x) at every step.

**Definition 7.5 — Per-dimension keys.** For density k ∈ {1,…,K} and dimension d ∈ {1,…,9}:

  K_u^(k,d) = HKDF-SHA3-256( IKM = K_u, salt = u, info = "Q216D/density{k}/dim{d}", L = 32 bytes )

**Definition 7.6 — Dimension-sealed data.** Data P bound to dimension (k,d) is sealed as
  C = AES-256-GCM.Encrypt( K_u^(k,d), nonce N, P, associated data "Q216D" ), with N a fresh 96-bit random nonce stored beside C.

Design notes:
- The full float64 is hashed, with no rounding to 1/1000, so differences smaller than 10⁻³ still change the output.
- The index i is hashed in, so reordering frames changes the output.
- Chaining allows streaming: one hash per frame, no stored history required.
- The 216 state bits are included, so trajectories with equal |Ψ| but different states hash differently.

---

## 7.2 Results

**Lemma 7.1 — Injective encoding.** For fixed h, the map (i, |Ψ|, σ) → enc_i(h) is injective, and enc has fixed length.

*Proof.* Each field has a fixed width and fixed position, and each field encoding is injective on its domain: 64-bit integers; float64 restricted to finite non-negative values with −0.0 normalized; the 216 state bits in 28 bytes. Two encodings that agree byte for byte agree in every field. □

**Proposition 7.1 (v2) — Path dependence / collision resistance.** Suppose an adversary finds two distinct trajectories (same u) with equal H_T. Then the same procedure yields a collision in SHA3-256.

*Proof.* Let the trajectories have lengths n and n′ with chain values H_j and H′_j, and suppose H_n = H′_{n′}. Compare the final-step inputs enc_{n−1}(H_{n−1}) and enc_{n′−1}(H′_{n′−1}).
- If they differ, they are two different inputs with the same SHA3 output: a collision.
- If they are equal, Lemma 7.1 gives n−1 = n′−1 (so n = n′), equal frame data at step n−1, and H_{n−1} = H′_{n−1}. Repeat the argument one step earlier.

The trajectories are distinct, so the recursion meets a step where the inputs differ, and that step is a SHA3 collision. If it reaches step 0 without one, the frame data agree everywhere, contradicting distinctness. (For different users u ≠ u′, the step-0 inputs differ and the same argument applies.) Generic collision search for SHA3-256 costs about 2^128 evaluations. □

**Proposition 7.2 (v2) — Forgery resistance.** Given a target H_T, producing any trajectory that hashes to it requires a SHA3-256 preimage at the final step, at a generic cost of about 2^256 evaluations.

*Proof.* The last step of any matching trajectory is a 76-byte input whose SHA3 output equals H_T. Finding such an input is a preimage attack on SHA3-256. □

**Theorem 7.3 — Resolution of Conjecture 7.2 (with its necessary condition).** Recovering the trajectory from H_T is infeasible exactly when the trajectory is hard to guess. For the public hash (Definition 7.3), an attacker who can enumerate likely trajectories (for example, by re-running a deterministic engine from known initial conditions) can hash each candidate and compare, so one-wayness is only as strong as the trajectory's unpredictability. For the keyed hash (Definition 7.4), if HMAC-SHA3-256 is a pseudorandom function, H_T reveals nothing about the trajectory to anyone without K_u, whatever the trajectory's entropy.

*Proof sketch.* Public case: inversion reduces to guessing plus Proposition 7.2. Enumeration succeeds with probability equal to the guessed mass; SHA3 adds no secrecy beyond that. Keyed case: under the PRF assumption, the chained outputs are computationally indistinguishable from random strings to a party without K_u, so no algorithm can extract trajectory information with more than negligible advantage. □

**Consequence.** Use Definition 7.4 (keyed) for anything that must stay secret, such as per-user memory fingerprints. Use Definition 7.3 (public) only for integrity or audit trails where anyone may verify.

**Proposition 7.4 — Per-dimension key independence.** If HKDF-SHA3-256 is a secure key-derivation function, the keys K_u^(k,d) for distinct (k,d), and for distinct users, are computationally indistinguishable from independent uniform 256-bit keys. Compromising one dimension key reveals nothing about another dimension key or about K_u. □ (Standard HKDF security, applied to distinct info and salt labels.)

**Proposition 7.5 — Dimension-sealed confidentiality and integrity.** Under the standard security of AES-256-GCM (IND-CCA confidentiality and ciphertext integrity), data sealed under K_u^(k,d) cannot be read or undetectably altered without that key. This holds provided no nonce repeats under the same key; with random 96-bit nonces, cap use at 2^32 messages per key. □

---

## 7.3 Empirical verification

Script: `q216d_traj_v2_tests.py` (Python 3 + `cryptography`). Three independent runs, December 1, 2026:

| Test | Run 1: Claude workspace | Run 2: Kaggle | Run 3: Kaggle | Expected if secure |
|---|---|---|---|---|
| A. Distinct outputs (2,000 histories) | 2,000 / 2,000 | 2,000 / 2,000 | 2,000 / 2,000 | all distinct |
| B. Collision search, 20 s | 3,617,520 tries, none | 1,459,693 tries, none | 1,552,599 tries, none | none (needs ~2^128) |
| C. Swap entries 3 and 31 | different hash | different hash | different hash | different |
| D. Match first 8 / 12 / 16 bits by appending one value | 85 / 356 / 86,266 tries | 484 / 1,773 / 10,535 tries | 108 / 56 / 33,546 tries | about 2^8 / 2^12 / 2^16 on average; full 256 bits ≈ 10^65 years |
| E. Avalanche (10⁻⁹ change) | 128.3 / 256 bits | 128.1 / 256 bits | 127.5 / 256 bits | ≈ 128 |
| F. Same trajectory, two users; attacker without key | unrelated; no match | unrelated; no match | unrelated; no match | no match |
| G. Known-plaintext attack on sealed data | 8 keystream bytes, no key info | same | same | no key recovery |
| G. One-bit tamper | refused | refused | refused | refused |
| G. Wrong dimension's key | refused | refused | refused | refused |

Run differences: B differs with machine speed. D counts are random; each search starts fresh and is one draw from a geometric distribution with mean 2^n, so a smaller target can occasionally take fewer tries than a larger one (run 3: 56 tries for 12 bits vs 108 for 8 bits). Across the three runs, the averages are 226 / 728 / 43,449 tries, consistent with 2^8 = 256, 2^12 = 4,096 (high variance at n = 3) and 2^16 = 65,536. Hash and key values differ per run because keys are fresh random secrets each run.

---

## 7.4 Scope of the claim

- The security in this section comes from SHA3-256, HMAC, HKDF and AES-256-GCM, which are standard, publicly analyzed primitives. It does **not** come from the Q216D representation functions, and nothing here claims the Ψ dynamics are cryptographic.
- What Q216D contributes is structure: a path-dependent, per-user fingerprint of the state trajectory, and a key hierarchy that mirrors the density × dimension layout, so each memory dimension can be sealed and shared independently.
- Post-quantum status: SHA3-256 and AES-256 keep roughly 128-bit security against known quantum attacks (Grover's algorithm), and they are not lattice-based. If keys are ever exchanged between parties, use a hybrid key exchange (classical plus a NIST post-quantum KEM), since lattice KEMs are under active cryptanalytic scrutiny.

## 7.5 v2.1 hardening (review of v2, December 1, 2026)

A review of v2 found seven gaps that Test 4 did not cover. Each was demonstrated in code (`q216d_v21_gap_tests.py`) and then closed.

| # | Gap in v2 | Demonstrated | v2.1 fix | Re-test |
|---|---|---|---|---|
| 1 | Prefix extension: anyone holding a public H_T can compute valid hashes of longer trajectories | Extended without knowing the trajectory | Keyed chain everywhere, plus a finalization step H_T = MAC("final" ‖ n₈ ‖ H_n) that binds the length | Extension fails |
| 2 | Rollback and slot swap: an old sealed record, or a record moved to another slot in the same dimension, still decrypts | Old "balance=10" accepted | Associated data = version ‖ u ‖ k ‖ d ‖ slot ‖ record version; keep a trusted latest-version counter | Both refused |
| 3 | Nonce reuse in AES-GCM reveals plaintexts | Second message recovered in full | AES-256-GCM-SIV (nonce-misuse resistant), or XChaCha20-Poly1305 with 192-bit nonces | Recovered output is garbage |
| 4 | Float determinism: the same math computed in a different order gives different float64 bits, so honest verification fails across machines | 3 orders → 2 different hashes | Hash fixed-point integers q = round(|Ψ| · 10⁹) | 3 orders → 1 hash |
| 5 | Timing: hashes compared with == | Code review | Use constant-time comparison (hmac.compare_digest) | n/a |
| 6 | Key reuse: K_u used both as HMAC key and HKDF master | Code review | Derive separate keys per purpose: K_traj, K_seal, … from K_u | n/a |
| 7 | No forward secrecy: one leaked K_u opens all past records | Design review | Key epochs with a one-way ratchet: K_{e+1} = KDF(K_e); delete K_e (and K_u after deriving epoch 0) | Past epochs unrecoverable from a later key |

Remaining cautions:
- Fix 4 reduces float mismatches but does not eliminate them; a value right at a rounding boundary can still split. The robust option is computing Ψ in deterministic fixed-point or integer arithmetic, or hashing only the exact state bits σ plus a coarser |Ψ|.
- Fix 2 needs the version counter stored somewhere the attacker cannot roll back, such as a server, a hardware monotonic counter, or a signed log.
- Sharing keys between users (thruster links) needs a hybrid post-quantum key exchange (X25519 + ML-KEM) so that it doesn't depend on lattices alone.

## 7.6 Open problems (updated)

- Replace v1 everywhere it appears in engine code, and version-tag stored hashes ("v2").
- Decide the K_u lifecycle: generation, storage (hardware keystore or OS keychain), rotation, and recovery.
- Specify how dimension keys are shared when thrusters link (dim-5 mirror state), for example by wrapping K_u^(k,d) under the receiving user's key.
- External review: have a cryptographer check the encoding and key hierarchy before any public or commercial claim.
