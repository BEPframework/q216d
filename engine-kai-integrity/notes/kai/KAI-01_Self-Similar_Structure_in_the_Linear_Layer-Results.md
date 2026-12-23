# KAI-01 Generation 2 — Self-Similar Structure in the Linear Layer

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Method: each part of the linear layer L = π∘ρ∘D∘θ of KAI-01 generation 2 was written out as an exact 2,592 × 2,592 matrix over GF(2) (column i = the layer applied to unit state i). Then: the smallest n with Aⁿ = I (the order), and the dimension of the space of states that Lⁿ leaves unchanged, from exact GF(2) ranks (`gf2.py`). Check: the product of the part matrices equals the matrix of L, and L has full rank (2,592). Run in the Claude cloud workspace.

## 1. Results

| Part | Order (Aⁿ = I) |
|---|---|
| θ (thruster and density parities) | **2**: θ is its own inverse |
| D (density mix) | **2**: D is its own inverse |
| ρ∘π with the Mirror Bridge | 72 |
| L, the whole layer | more than 400 (not reached) |

| n | 1 | 2 | 3 | 4 | 6 | 8 | 9 | 12 | 18 | 24 | 36 | 72 | 144 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Dimension of states with Lⁿx = x | 28 | 53 | 82 | 89 | 157 | 149 | 82 | 257 | 157 | 429 | 257 | 429 | 693 |

A random invertible matrix of this size usually leaves no nonzero state unchanged, or only a 1-dimensional space. KAI-01's linear layer leaves a 28-dimensional space (2²⁸ states) unchanged in one application, and a 693-dimensional one after 144. Odd factors add nothing beyond 3 (L⁹ fixes no more than L³), so the structure comes from powers of 2 and of 3, the factors of 12 and 18.

## 2. Why: the "fractal" squaring rule

Over GF(2), (a + b)² = a² + b² whenever a and b commute. This is the same rule that makes simple cellular automata such as Rule 90 draw Sierpiński triangles: squaring a sum of shifts just spaces the shifts out.

- **D** = 1 + s₁ + s₂, where s₁ moves one density and rotates by 1 bit, and s₂ moves seven densities and rotates by 10. These commute, so D² = 1 + s₁² + s₂². But s₁² moves 2 densities and rotates by 2, and s₂² moves 14 ≡ 2 densities and rotates by 20 ≡ 2: they are the same operation. So s₁² + s₂² = 0, and D² = 1. This is the algebraic form of the cancellation behind the 8-box trail: rotations differing by 9 (half a word) and taps differing by 6 (half a row).
- **θ** adds row and column parities broadcast across 12 words. Applied twice, the added parities cancel (computed: θ² = I). This appears to come from the grid's even size, 12 × 12. Keccak uses a 5 × 5 grid, and its θ is not its own inverse (its inverse is dense, which its designers chose deliberately).

## 3. What it means

- **Not a break.** Involutions are used deliberately in some ciphers, and fixed spaces of the linear layer alone do not give an attack. An attack would also need the space to survive the nonlinear step and the round constants.
- **But it is far more structure than a random layer has,** and structure is what invariant-subspace and symmetry attacks feed on. It also shows why the 8-box trail exists, and it adds weight to an item already open: the round constants enter only one word (0, 0), so they break little of this symmetry.
- **The Q216D number 12 is part of the cause.** The even grid size makes θ an involution, and 12 and 18 set the periods in the table.

## 4. For generation 3

1. Choose density-mix taps and rotations so that s₁² ≠ s₂², and more generally so D has large order. Re-test D² ≠ I.
2. Make θ's inverse dense, for example by changing which parities are added so they no longer cancel in pairs on a 12 × 12 grid.
3. Spread the round constants over more than one word, to break the 12-fold translation symmetry.
4. Target: the space fixed by L should be as small as for a random layer (dimension 0 or 1), and the order of L large. These checks take about 2 minutes with the code in this document.
