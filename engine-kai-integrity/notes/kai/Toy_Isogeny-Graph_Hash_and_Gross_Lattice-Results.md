# Toy Isogeny-Graph Hash (CGL) with a VOID/VECTOR Mirror Walk, and a Gross Lattice

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Code: `cgl_toy.py`. Run in the Claude cloud workspace (Python, numpy). **A learning project with toy primes: nothing here is secure.**

## 1. What was built

- **The supersingular 2-isogeny graph** for p = 431 and p = 1019. Arithmetic is in F_{p²} = F_p[i]/(i² + 1). The vertices are the supersingular j-invariants, found by breadth-first search from j = 1728. Two vertices are joined when the classical modular polynomial Φ₂ vanishes on them. Check: Φ₂(1728, 1728) = Φ₂(1728, 287496) = Φ₂(0, 54000) = 0 over the integers.
- **The CGL hash** (Charles, Goren and Lauter). A walk without backtracking: at each vertex, the 3 neighbours minus the one just left leave 2 choices, and each message bit picks one. The hash is the final j-invariant.
- **The Q216D mirror walk.** The VOID strand walks the message bits and the VECTOR strand walks their complement. The output is the pair of endpoints.
- **The Gross lattice of j = 1728.** With i² = −1, j² = −p and k = ij, its endomorphism ring is the maximal order O₀ = ℤ⟨1, i, (i + j)/2, (1 + k)/2⟩. The Gross lattice {2x − trd(x)} then has basis 2i, i + j, k.

## 2. Results

| | p = 431 | p = 1019 |
|---|---|---|
| Vertices found / predicted (⌊p/12⌋ + 2, since p ≡ 11 mod 12) | 37 / 37 | 86 / 86 |
| Neighbours per vertex | 3 for every vertex | 3 for every vertex |
| j-invariants already in F_p | 21 | 26 |
| Largest eigenvalues (Ramanujan bound for the second: 2√2 = 2.828) | 3, 2.773, 2.718 | 3, 2.770, 2.758 |
| Distance from uniform after 2 / 4 / 6 / 8 / 12 / 16 / 24 steps | 0.89 / 0.65 / 0.24 / 0.13 / 0.05 / 0.04 / 0.03 | 0.95 / 0.85 / 0.50 / 0.22 / 0.07 / 0.04 / 0.03 |
| Same distance for perfectly uniform sampling (noise floor) | 0.02 | 0.03 |
| Messages to first collision, single walk (median of 20; birthday √(πN/2)) | 10 (7.6) | 13 (11.6) |
| Messages to first collision, mirror pair (median of 20; birthday for N² outputs) | 46 (46.4) | 77 (107.8) |
| Gross lattice of j = 1728: Gram matrix | [[4, 2, 0], [2, 432, 0], [0, 0, 431]] | [[4, 2, 0], [2, 1020, 0], [0, 0, 1019]] |
| Its successive minima | 4, 431, 432 | 4, 1019, 1020 |

Distances are total variation, measured on 20,000 random messages per length.

## 3. Reading

- **The graph behaves as the theory says.** The vertex count matches the formula exactly, every vertex has 3 neighbours, and the second eigenvalue stays under 2√2 (the Ramanujan property). That property is why walks mix fast: after about 12–16 steps the endpoint is close to uniform.
- **The toy is trivially breakable, as expected.** With 37 or 86 possible outputs, collisions appear after about 10 messages. A real CGL hash needs p around 2²⁵⁶, and it is far slower than SHA-3.
- **The mirror walk widens the output, but adds no new hardness.** The pair behaves roughly like two hashes (collisions near the N² birthday figure for p = 431, somewhat earlier for p = 1019 over 20 trials). But the VECTOR walk is fixed by the same message, so the pair is no harder to attack than a single walk in a graph with N² vertices would be. That's a size gain, not a new kind of security.
- **The Gross lattice shows the hidden weakness of this start.** Its first minimum, 4, comes from 2i, the automorphism i of y² = x³ + x: that is the extra symmetry of j = 1728. Because the start curve's endomorphism ring was written down exactly, this walk is in the known weak case: when the starting curve's endomorphism ring is known, collisions and preimages for CGL can be computed. A real CGL deployment must start from a curve whose endomorphism ring nobody knows, and generating one verifiably is itself an open problem.

## 4. What this means for Q216D

Isogeny graphs are a real, mathematically grounded source of hardness, and walking them is the natural "path through a structure" picture that fits your hierarchy. But the security comes from the size of the graph and from an unknown endomorphism ring, not from how the walk is labelled. VOID/VECTOR pairing can organise the walk, but it doesn't make it harder. For a Q216D post-quantum signature in the future, the relevant work is SQIsign-style isogeny signatures, which use exactly the Gross lattice and endomorphism-ring machinery shown here.
