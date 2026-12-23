# KAI-01 Statistical Tests and Generation 3 Linear Layer — Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026 — EXPERIMENTAL, not reviewed.*

Run by Claude in the cloud workspace. Scripts: `kai01_stats.py`, `kai01_gen3_lib.py`, `kai01_gen3_final.py` (need `kai01.py`, `kai01_gen2.py`, `gf2.py` from the engine folder).

## Part 1 — Statistical quality of KAI-01 generation 2

Single-block messages (255 random bytes), 2,000 messages, 64 input bit positions spread across the block, 256 output bits. SHA3-256 run through the same test as a reference.

| Rounds | Mean output-bit flip rate | Range over input bits | Largest strict-avalanche deviation | Output bits never flipped |
|---|---:|---:|---:|---:|
| 1 | 0.095 | 0.021–0.180 | 0.50 | 13,425 of 16,384 cells |
| 2 | 0.5000 | 0.4986–0.5013 | 0.043 | 0 |
| 3 | 0.4998 | 0.4982–0.5016 | 0.048 | 0 |
| 6 | 0.5000 | 0.4985–0.5017 | 0.051 | 0 |
| 24 (full) | 0.4999 | 0.4986–0.5013 | 0.049 | 0 |
| SHA3-256 (reference) | 0.5000 | 0.4985–0.5019 | 0.044 | — |

The noise floor for the largest deviation over 16,384 cells at 2,000 messages is about 0.047, so rounds 2 and above are indistinguishable from SHA3-256 on this test.

Output balance at full strength (20,000 messages through `kai01()`):

| Inputs | Bit frequency range | Largest bit bias | Byte chi-square (255 df) | Distinct outputs |
|---|---|---:|---:|---:|
| Random 32-byte messages | 0.4911–0.5105 | 2.97 sd | 252.0 | 20,000 |
| Counter messages 0, 1, 2, … | 0.4891–0.5075 | 3.08 sd | 260.1 | 20,000 |

**Reading.** Generation 2 diffuses fully in 2 rounds and passes these tests. This is necessary, not sufficient: published hashes with practical reduced-round collisions also pass avalanche tests after a few rounds. Security rests on trail bounds and outside cryptanalysis.

## Part 2 — Generation 3 linear-layer candidates

Measure: for the round's linear layer L (a 2,592 × 2,592 matrix over GF(2)), the dimension of the fixed space of Lⁿ, i.e. how many independent states L^n leaves unchanged. Smaller means fewer invariant structures for an attacker to build on. Every candidate was checked to be invertible.

| Candidate | n = 1 | 2 | 3 | 4 | 6 | 8 | 12 | 24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Gen 2 (θ, mix rotations 1/10, Mirror Bridge) | 28 | 53 | 82 | 89 | 157 | 149 | 257 | 429 |
| Mix rotations 1/4 | 31 | 59 | 85 | 101 | 163 | 161 | 269 | 441 |
| Mix rotations 1/7 | 34 | 58 | 84 | 95 | 158 | 155 | 253 | 417 |
| Gen 2 without the Mirror Bridge | 34 | 64 | 102 | 106 | 186 | 178 | 304 | 520 |
| Bridge = reversal then rotate 4 or 5 | 28 | 53 | 82 | 89 | 157 | 149 | 257 | 429 |
| Bridge = random bit shuffle (5 shuffles) | 12–14 | 24–25 | 24–26 | 42–44 | 48–49 | 72–75 | 84–87 | 142–146 |
| **G3a: θ, mix 1/7, random-shuffle bridge** | **11** | **22** | **23** | **39** | **46** | **65** | **79** | **133** |
| G3b: non-involutive θ, mix 1/7, random-shuffle bridge | 12 | 23 | 26 | 40 | 47 | 65 | 80 | 133 |

Avalanche of full rounds (random states, 1,000 samples, 32 input positions): gen 2 0.098 / 0.5000 / 0.5000 and G3b 0.089 / 0.4999 / 0.5000 at 1 / 2 / 3 rounds. No loss of diffusion.

**Findings.**
1. **The Mirror Bridge is exactly a full 18-bit reversal** (pole swap plus dimension reversal). It is better than no bridge (fixed spaces 28 vs 34 at n = 1), but it is a reflection: every reflection tested gives identical numbers, and every random non-symmetric shuffle is about 3× better. Symmetry is what slide and rotational attacks exploit, so the reflection is a liability in a hash.
2. **Changing only the density-mix rotations** (so they no longer differ by 9) removes that step's involution but does not shrink the fixed spaces on its own.
3. **Breaking θ's involution is subtle.** With 12 words per row, row parities cancel, so every θ of this form is its own inverse; composing two θ steps with different constants is still an involution (they commute). Adding the column term with alternating rotation (`theta_alt`) works and stays invertible; two other attempts lost rank (2,588). It made no measurable difference here.
4. **Recommendation for generation 3:** G3a. Keep θ, use density-mix rotations 1 and 7, and replace the Mirror Bridge reflection with a fixed non-symmetric bit permutation (the one used: `random_bridge_1` in `gen3_final.json`; any fixed shuffle performs alike). Then redo the 2-round and 3-round trail bounds and the statistical tests on G3a before any further claims.

## What this does and does not show

- Fixed-space dimension is one structural indicator, not a security proof.
- KAI-01 generation 2's proven result is unchanged: minimum 2-round differential and linear trail weight 16. Bounds for 3 or more rounds, and outside cryptanalysis, are still needed before KAI-01 can be called secure. Until then, use `dual_hash()`, which is never weaker than SHA3-256.
