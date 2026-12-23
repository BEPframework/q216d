# Q216D Latent Memory — B1 and B2 Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 8, 2026*

Plan: `Q216D Latent Memory - Readable and Sealed Layers (test plan).md`, Section 5. Code: `kai01.py`, `kai01_gen2.py` (unchanged), plus a batched generation 2 hasher written for this test. The batched hasher matched `kai01_gen2.kai01` on 30 messages of 0–600 bytes at 1 and 24 rounds. Run in the Claude cloud workspace (fourth machine).

**Stored state used.** This is a stand-in, not real model data. A seeded 896-value vector (the hidden size of a 0.5B model) was projected by a fixed seeded matrix into 2,592 values (one Rocket) and stored as Q16 fixed point, big-endian int32: 10,368 bytes.

## B1 — exact reproduction

| Check | Result |
|---|---|
| Generation 1 and 2 test vectors (6) | 6 of 6 match |
| `dual_hash("abc")`, generations 1 and 2 | both match |
| Same seed serialized twice | byte-identical |
| Different seed | different bytes |

## B2 — every change detected

| Check | Undetected |
|---|---:|
| All 82,944 single-bit flips, KAI-01 at 1 round | 0 |
| Same, 2 rounds | 0 |
| Same, 24 rounds | 0 |
| Same, `dual_hash` inner SHA3-256 | 0 |
| 20,000 random changes of 2–64 bits, 24 rounds | 0 |
| 5,000 different stored states | 5,000 distinct digests |

**Reading.** The pipeline hashes exactly what it stores, and it does so reproducibly. Zero misses at 1 round is expected here and says nothing about strength: a flip in any of the 41 absorbed blocks is carried through the remaining blocks' permutations. The structured 1-round differences of Generation 1 doc Section 9 (433 that never reach the output) are low-weight rectangle patterns, not single flips. These are integrity checks only; no security claim follows (Section 5 of the KAI-01 generation 1 doc applies).

## Not run yet

- B3 (keyed per-user binding) and B4 (leakage to a neural reader): after the generation 3 fixes.
- Sealing with KAI v2/v3 slot keys: needs `q216d_fixed.py` in the run.
- Part A (real hidden states): `q216d_neuralese_A1A2_colab.py`, to be run on Colab (T4). Its Rocket and probe code was smoke-tested on synthetic data on Nico's computer: shapes correct, ridge R² F 0.966 / S 0.925 / C1 1.000 on random data, 0.1–0.3 s per probe.
