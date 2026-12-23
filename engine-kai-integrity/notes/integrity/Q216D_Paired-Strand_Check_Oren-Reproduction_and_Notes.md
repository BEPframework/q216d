# Q216D Paired-Strand Check — Reproduction and Notes

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's package `Q216D_Strand_Study.zip` (`strand.py`, `Strand_Study.md`, `strand.json`). Rerun unchanged in the Claude cloud workspace. Its `q216d_fixed.py` is byte-identical to the project copy (SHA-256 `b9c88e07…c855c9b`).

## 1. Reproduction

All counts match Oren's exactly. Each row gives harmful trials caught among those that changed the output.

| Fault | Changed / attempts | Base | Mirror | Grouping by representation | Grouping + R2/R3 | Full recompute |
|---|---:|---:|---:|---:|---:|---:|
| Noise off for one step | 1,200 / 1,200 | 1,200 | 1,200 | 1,200 | 1,200 | 1,200 |
| Wrong generator state | 1,200 / 1,200 | 1,200 | 1,200 | 1,200 | 1,200 | 1,200 |
| Frozen frame | 1,200 / 1,200 | 1,200 | 1,200 | 1,200 | 1,200 | 1,200 |
| Signal corrupted, random lane | 1,034 / 1,200 | 0 | 416 | 416 | 498 | 1,034 |
| One side of a matched pair corrupted | 930 / 1,085 | 0 | 822 | 822 | 825 | 930 |
| Both sides corrupted equally | 1,066 / 1,085 | 0 | 0 | 0 | 47 | 1,066 |
| Shared wrong generator | 1,200 / 1,200 | 0 | 0 | 0 | 0 | 0 |
| False alarms, honest steps | — | 0 / 1,200 | 0 / 1,200 | 0 / 1,200 | 0 / 1,200 | 0 / 1,200 |

Median time per check (µs), this machine / Oren's: full recompute 1,530 / 1,621; base 315 / 340; mirror 323 / 339; grouping 310 / 333; grouping + R2/R3 311 / 331. The checks cost about 20% of a recomputation.

## 2. What each part does

- **The base checker is a partial, independently written recomputation.** It regenerates the step's random draws from the trusted pre-step generator state with its own SplitMix64, checks every flip decision against them, and inverts the stability update to get the range of possible signal drain. It never computes a signal. That is why it catches noise-off, wrong-generator and frozen faults: it reproduces the randomness exactly. It needs the trusted previous state, including the 64-bit generator state (about 3.3 kbit).
- **The mirror check uses duplication already built into the engine.** When dimensions d and 10 − d hold opposite poles, both evaluate the same representation with the same inputs, so their signals, and therefore their drains, must agree. The "grouping" arm, which just groups lanes by active representation, gives identical results (asserted on every trial). So the gain comes from two lanes computing the same function, which the mirror pairing guarantees happens often.
- **Limits.** If both lanes are wrong in the same way (as from a bug in one representation's code), they still agree, and the check sees nothing (0 / 1,066). Both run on the same machine from the same model specification, so a shared wrong generator state defeats everything, full recomputation included.

## 3. R2 and R3 are the same function in the engine

`q216d_fixed.py`, lines 155–156:

```
def R2(t, p): return mul(p.A, fcos(mul(p.omega, t) + p.phi))
def R3(t, p): return mul(p.A, fcos(mul(p.omega, t) + p.phi))
```

In `Q216D Math Formalization.docx`, R2 is the complex wave Z(t) = A·cos(ωt + φ) + i·A·sin(ωt + φ), and the same document notes R3(t) + i·R4(t) = A·e^{i(ωt+φ)}. So by its own definition R2 = R3 + i·R4. The real-valued engine keeps only the real part, which makes R2 identical to R3. Nico should decide whether R2 should carry a signal of its own (for example the phase ωt + φ, or a combination of both parts), or whether the duplication is intended.

## 4. A candidate invariant for "both lanes wrong"

R3 (and R2) give A·cos(θ) and R4 gives A·sin(θ) with the same θ = ωt + φ, since the engine scales every dimension's parameters identically. In any density where one lane runs R2 or R3 and another runs R4, the two signal magnitudes must satisfy cos²θ + sin²θ = 1, that is |sig₃|² + |sig₄|² = A². The drain intervals bound both magnitudes, so the identity can be checked without computing either signal. It uses a different function (sine against cosine), so it can catch a cosine lane corrupted on both mirror sides, which the mirror check cannot. It applies only while the drain cap does not bind. Suggested as the next test.
