# KAI-01 Generation 1 — Design and First Attacks

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 6, 2026*

Code: `kai01.py`. Tests: `kai01_tests.py` (needs only `numpy`). Seed 20261206. Run on two machines (Claude cloud workspace; Linux VM on the author's PC) with identical test vectors.

**Status: experimental.** KAI-01 is a new hash design that has had about two minutes of attack by one party. It must not protect anything by itself. `dual_hash()` wraps it with SHA3-256 so the result is never weaker than SHA3-256.

## 1. Result

Generation 1 is a working sponge hash on the Q216D Rocket state. Under the attacks run here it mixes completely by round 3, reaches the maximum possible algebraic degree for its round count, and resists the quick collision search from round 3 on. It is specified at 24 rounds. Its clear weak spot is a family of cheap 4-bit differences that pass the first mixing step unchanged; that is the main item for generation 2.

## 2. Design

| Element | KAI-01 generation 1 |
|---|---|
| State | One Rocket: 12 thrusters × 12 densities × 9 dimensions × 2 poles = 2,592 bits, held as a 12 × 12 grid of 18-bit words (9 VOID bits, 9 VECTOR bits) |
| θ, spreading | Each word absorbs the parity of the two neighbouring thrusters and the two neighbouring densities. One input bit changes 49 bits. |
| ρ, bit movement | Each word is rotated by its own fixed amount (triangular numbers mod 18), which carries bits between VOID and VECTOR |
| π, word movement | Word (t, k) moves to (k, t + k). On odd squares the Mirror Bridge map is applied: dimension d goes to 10 − d and the poles swap |
| χ, nonlinear step | Along the nine dimensions of each pole: a[d] ← a[d] ⊕ (¬a[d+1] ∧ a[d+2]) |
| ι, symmetry breaking | An 18-bit constant per round from the binary digits of the golden ratio |
| Sponge | Rate 2,048 bits, capacity 544 bits, 24 rounds, 256-bit output |

Everything is an exact bit operation. The stability dynamics, noise and floating-point representations of the Q216D engine are not used: a hash cannot contain randomness.

**Gate 0, is it a permutation?** The linear part has full rank, 2,592 of 2,592. The 9-bit χ map is a bijection. The 24 round constants are distinct.

## 3. Attack results

**Gate 1, diffusion** (16,384 samples, 24 input bits, 2,592 output bits each).

| Rounds | Share of output bits flipped | Output bits never affected | Largest bias from ½ |
|---:|---:|---:|---:|
| 1 | 3.8% | 58,694 | 0.500 |
| 2 | 49.3% | 657 | 0.500 |
| 3 | 50.0% | 0 | 0.017 |
| 4–8 | 50.0% | 0 | 0.016–0.018 |

Sampling noise alone gives a largest bias of about 0.017. From round 3 the output difference is indistinguishable from random at this sample size.

**Gate 2, differential and linear.**

- The 9-bit χ box has maximum differential probability 128/512 and maximum linear correlation 256/512. Its nonlinearity is weak per box, as in SHA-3, so strength has to come from many active boxes.
- Lowest-weight differential trails found by greedy search (weight w means probability 2⁻ʷ). Greedy search gives an upper bound: a real search will find lower.

| Rounds | Single-bit start | 4-bit θ-kernel rectangle | 2 bits in one word |
|---:|---:|---:|---:|
| 1 | 96 | 8 | 148 |
| 2 | 1,357 | 112 | 1,471 |
| 3 | 2,964 | 894 | 3,066 |
| 4 | 4,584 | 2,488 | 4,684 |

Linear trails were not searched.

**Gate 3, algebraic degree.** Sums over 16-bit cubes were zero on every output bit for rounds 1–3 and non-zero on 47–51% of output bits from round 4. Degree therefore reaches at least 16 after 4 rounds, the maximum possible for a degree-2 round (2⁴).

**Gate 4, reduced-round collisions** (846 message differences × 4,096 message pairs each, equal 256-bit digest).

| Rounds | Best collision count for one difference | Differences giving any collision |
|---:|---:|---:|
| 1 | 4,096 / 4,096 | 160 |
| 2 | 278 / 4,096 | 19 |
| 3 | 0 / 4,096 | 0 |
| 4 | 0 / 4,096 | 0 |

One and two rounds are broken outright. The second machine found 161 and 18 in the right-hand column; tie-breaking in candidate selection differs between numpy versions.

**Full 24 rounds, sanity only.** 20,000 counter inputs gave 20,000 distinct outputs with 49.998% ones. Speed is about 158 kB/s in the numpy reference.

## 4. Test vectors

| Input | KAI-01 |
|---|---|
| empty | `740c5084d4295655630a56bb3f06333632a32aca5dc973fcad25aeb9cd1c0a23` |
| `abc` | `53a2feabda4bcc6e4a157cc98f59fc294889d1ca5d4417842dba4de0f0dedc79` |
| 1,000 × 0xA5 | `9637467bd7a29ba529ebd2b53e8283e69afc6eb7be73fdb0485fe969b50873e8` |
| `dual_hash(abc)` | `7821f28b50e2a5373edcca3d1324f300b8031b071954f41765c6bef465d11151` |

## 5. What these results do not show

- No lower bound on trail weight. The tables show trails that were found, not proof that cheaper ones do not exist.
- The attacks are the simplest of their kind. Linear cryptanalysis, rebound and internal-differential attacks, algebraic attacks beyond 16-bit cubes, zero-sum distinguishers and symmetry attacks were not tried.
- Two rounds were broken in seconds. A specialist would reach further. The 24-round figure is a provisional margin copied from SHA-3's practice, not a derived number.
- No side-channel or implementation analysis. 18-bit words do not fit processor words, so a fast implementation needs thought.

## 6. Generation 2 list

1. **θ kernel.** Four bits on a rectangle of the 12 × 12 grid cancel both parities and pass θ unchanged (1-round weight 8, 2-round weight 112). Enumerate kernel trails properly and change θ, π or the rotation offsets to make them expensive.
2. **Trail bounds.** Replace greedy search with an exhaustive or solver-based search for the first three rounds, for differential and linear trails.
3. **Round constants.** They enter one word only. Test for slide and rotational symmetries across the grid.
4. **True pair interaction.** χ acts inside each pole; VOID and VECTOR meet only through ρ and the mirror map. Test a χ variant that multiplies a VOID bit by a VECTOR bit directly.
5. **Derive the round count** from the best attack and the best trail bound, with a stated margin.
6. **Outside attack.** Publish the specification and vectors and invite breaks. Nothing above substitutes for this.

## 7. Generation 2 candidate: the nonlinear step done as VOID and VECTOR (added December 6, 2026)

Code: `kai01g2.py`. Tests: `kai01g2_tests.py`. Same gates and seed; the test harness uses fewer samples than Section 3, so generation 1 figures differ slightly from that section.

In generation 1, VOID bits only ever multiply VOID bits. In the candidates each strand is transformed by the other in two half-steps: VOID ← VOID ⊕ T(partner VECTOR), then VECTOR ← VECTOR ⊕ T(partner new VOID), with T(a)[d] = ¬a[d+1] ∧ a[d+2]. "Pair" partners dimension d with d. "Mirror-pair" partners d with 10 − d, the Q216D pairing. Both boxes are permutations of all 262,144 values. Nothing else changes.

| Measure | Generation 1 | Pair | Mirror-pair |
|---|---:|---:|---:|
| First round with algebraic degree ≥ 16 | 4 | 3 | 3 |
| 16-bit cube sums non-zero at round 3 | 0% | 34.6% | 39.4% |
| 4-bit cube sums non-zero at round 2 | 0.5% | 17.2% | 18.8% |
| Output bits never affected after 2 rounds | 466 | 12 | 7 |
| Round at which mixing is complete | 3 | 3 | 3 |
| Lowest trail weight found, kernel rectangle, 1 / 2 / 3 rounds | 8 / 112 / 894 | 8 / 112 / 904 | 8 / 112 / 894 |
| Reduced-round collisions found at 1 / 2 / 3 rounds | yes / yes / no | yes / yes / no | yes / yes / no |
| Best 2-round collision count of 4,096 | 299 | 278 | 276 |
| Speed, numpy reference | 98 kB/s here, 158 kB/s in Section 3 | 153 kB/s | 156 kB/s |

Reading: pairing the strands raises algebraic degree one round sooner and tightens early mixing at no cost in speed. It does not change differential behaviour, because the cheap differences come from the linear step θ, not from the nonlinear step. The mirror partner and the same-dimension partner are not distinguishable in these tests. Mirror-pair is adopted as the generation 2 nonlinear step because it costs nothing and matches the Q216D pairing; the θ kernel remains the open weakness.

## 8. Generation 2: linear layer study and final definition (added December 6, 2026)

Code: `kai01_gen2.py` (the generation 2 hash) and `kai01_linear_study.py` (the comparison).

**Correction to Sections 1, 3 and 6.** The trail tables in Section 3 counted a free linear layer in front of the first nonlinear layer, which is not the convention used for SHA-3, and Section 1 called the 4-bit rectangle a clear weak spot. Counted the standard way (r nonlinear layers with r − 1 linear layers between them), generation 1's cheapest trails found are 16 over 2 rounds and 120 over 3. Every parity-based mixing step has such a kernel, SHA-3's included: Keccak-f[1600] has proven minimum trail weights of 8 over 2 rounds and 32 over 3 (Daemen and Van Assche 2012; Mella, Daemen and Van Assche 2017). The rectangle is a property to manage, not a defect peculiar to KAI-01.

**Candidates.** All use ρ, π with the Mirror Bridge, and the mirror-pair nonlinear step.

- A: the parity θ of generation 1.
- C: parity θ followed by a density mix inside each thruster, W[t][k] ← W[t][k] ⊕ rot(W[t][k+1], 1) ⊕ rot(W[t][k+7], 10).
- E: density mix followed by a thruster mix, no θ.

The mixing constants are the first invertible ones in a fixed search order; the first constants tried had rank 2,544 of 2,592 and were rejected.

**Lowest-weight trails found.** Round 1 exact, later rounds greedy, starting from every state in eight structured families (all 2,592 single bits, all 22,032 in-word pairs, all 28,512 aligned pairs, all 78,408 rectangles, 60,000 sampled hexagons, and the mixing patterns). These are upper bounds on the true minimum.

| Candidate | 2 rounds | 3 rounds | 4 rounds | Bits changed by one input bit | Fully mixed at round | Rounds broken by collision search | Relative time |
|---|---:|---:|---:|---:|---:|---:|---:|
| A, parity θ | 16 | 120 | 692 | 49 | 3 | 2 | 1.00 |
| C, parity θ + density mix | 24 | 230 | 1,374 | 145 | 2 | 1 | 1.18 |
| E, two mixes, no θ | 20 | 161 | 769 | 9 | 4 | 2 | 1.46 |
| SHA-3 (proven minimum, for scale) | 8 | 32 | | 11 | | | |

**Decision.** Generation 2 uses C with the mirror-pair nonlinear step.

**Final checks on generation 2** (`kai01_gen2.py`): linear layer rank 2,592 of 2,592; the 18-bit box is a permutation; collision search with 3,600 message differences × 4,096 pairs found collisions at 1 round (1,456 differences) and none at 2 or 3 rounds; 20,000 counter inputs through 24 rounds gave 20,000 distinct outputs with 49.968% ones; about 121 kB/s in the numpy reference.

| Input | KAI-01 generation 2 |
|---|---|
| empty | `276f6d9876c61ed90803d1c869368742731c7fc5235758094710473696ea04d2` |
| `abc` | `1164c9ec09c875571050252a1a66043ccd55bfc7bda44fef73518bdfc0ee85ea` |
| 1,000 × 0xA5 | `c5849740746f4a5b24ba259cd20a2757f452854efab2380dd2660ccdb61a2b21` |
| `dual_hash(abc)` | `cf3966efb4b05efce99d344645d4801fbdfef0818fa9ef00be1a7c1a74060160` |

**Still open for generation 3.** Trail weights here are found trails, not lower bounds, and SHA-3's figures are proven minima, so the comparison flatters KAI-01 until an exhaustive search is done. Linear trails, symmetry and slide properties, and the round count are untouched. Section 5 applies unchanged.

## 9. Generation 2 under machine-learning and large-scale attack (added December 7, 2026)

Notebook code: `kai01_gen2_kaggle.py` (the same code was run as a notebook). Results: `kai01_gen2_colab_results.json`. Run on Google Colab, NVIDIA T4 GPU, PyTorch 2.14.1 (CUDA 13.0), numpy 2.4.6. Part 3 took 1.6 hours by its recorded timings. Part 3 was run in two separate sessions and gave identical figures (fixed seeds).

**Third machine.** All four generation 2 test vectors in Section 8 matched. The GPU implementation of the permutation equals the numpy reference bit for bit at 1, 2, 3, 5 and 24 rounds.

**Neural differential distinguisher** (method of Gohr, CRYPTO 2019). A residual network (three blocks, width 1,024) is trained for 3,000 steps of 2,048 fresh pairs to tell (P(x), P(x ⊕ D)) from (P(x), P(y)), then tested on 262,144 pairs it has not seen. 50% means nothing is detected; σ is the distance from 50% in standard deviations. Two views: the whole 2,592-bit state (stronger than any real attacker gets) and the first 256 bits only (what the hash outputs).

| Input difference D | View | 1 round | 2 rounds | 3 rounds | 4 rounds | 24 rounds |
|---|---|---:|---:|---:|---:|---:|
| One bit (VOID dimension 1) | full state | 100% | 49.79% | 50.18% | – | 49.93% |
| Mirror state (VOID 5 + VECTOR 5) | full state | 100% | 49.92% | 50.00% | – | 50.01% |
| Helix pair (VOID 1 + VECTOR 9) | full state | 100% | 49.93% | 49.96% | – | 50.08% |
| Rectangle (θ kernel) | full state | 100% | **99.98%** | 50.01% | 50.02% | 50.09% |
| One bit | digest only | 100% | 49.97% | 49.86% | – | 49.94% |
| Mirror state | digest only | 100% | 49.81% | 49.92% | – | 49.98% |
| Helix pair | digest only | 100% | 50.00% | 49.93% | – | 49.92% |
| Rectangle | digest only | 100% | **99.25%** | 49.79% | 49.98% | 50.05% |

"–": not run, because the two previous rounds were at chance. Every result at 3 rounds or more lies within 2.2σ of 50%. All eight 24-round controls lie within 1σ.

Reading: two rounds of generation 2 are distinguishable from the hash output alone, through the rectangle difference that passes θ unchanged. The density mix stops it by round 3. The three other differences show nothing at 2 rounds, but the greedy search in Section 8 already found a 2-round trail of weight 24, so 2 rounds are not secure against them either: the network did not learn what a classical attack would use.

**Neural inversion.** A network sees the 256-bit digest of a 64-bit message (one block, real padding) and guesses the 64 message bits, tested on 131,072 messages.

| Rounds | 1 | 2 | 3 | 4 | 24 |
|---|---:|---:|---:|---:|---:|
| Mean bit accuracy | 50.01% | 50.00% | 50.02% | 50.00% | 49.99% |

This test failed even at 1 round, which is plainly weak (the distinguisher reads it at 100%). The test is therefore too insensitive to say anything about later rounds, and no claim rests on it.

**Birthday collisions.** 8,388,608 random one-block messages, collisions counted on the first 36 output bits; 512.0 are expected by chance.

| Rounds | 2 | 3 | 4 | 24 |
|---|---:|---:|---:|---:|
| Collisions found | 503 | 544 | 514 | 517 |
| σ from expected | −0.4 | +1.4 | +0.1 | +0.2 |

The output is evenly spread from round 2 on.

**Differential collisions.** 4,000 low-weight message differences (single bits, helix pairs d ↔ 10 − d, rectangles, three adjacent bits) × 131,072 message pairs each, a collision being an identical first 256 output bits. 524,288,000 pairs per round count, about 36 times the search in Section 8.

| Rounds | Collisions | Differences giving any collision | Closest pair found |
|---:|---:|---:|---:|
| 1 | 55,837,139 | 433 of 4,000 | identical |
| 2 | 0 | 0 | 47 of 256 bits apart |
| 3 | 0 | 0 | 82 of 256 bits apart |

At 1 round, 433 differences never reach the output bits and collide in 98.4% of their pairs. From round 2, no collision in 524 million pairs.

**Result.** The strongest attack in this section breaks 2 of 24 rounds, through the θ-kernel rectangle already identified in Sections 6 and 8. No new weakness was found. This does not establish a security margin of 22 rounds: neural networks are not the strongest known tools against hash functions, classical cryptanalysis usually reaches further, and the inversion test was too weak to count. Section 5 and the generation 3 list in Section 8 stand unchanged.

No security claim is made for KAI-01.
