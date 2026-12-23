# Q216D Fixed-Point Engine — Port Notes and v2 Fixes

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026*

`q216d_fixed.py` is an integer-math (Q32 fixed-point) port of **Q216D Engine v1 core** (`representation.py`, `dimension.py`, `density.py`, `thruster.py`). Every number is a Python integer, so the same seed produces a bit-identical Ψ trajectory and fingerprint on every machine and Python version.

It runs in two modes:
- `Thruster(seed, engine="v1")` is the exact port of engine v1, kept so earlier results still reproduce.
- `Thruster(seed)`, equivalent to `engine="v2"` and the default, adds the five fixes below.

## Port changes (both modes)

| v1 | Fixed-point port |
|---|---|
| `random.random()`, unseeded (never reproducible) | SplitMix64 from a 64-bit seed; the seed can be derived from a key (`seed_from_bytes`) |
| `math.sin/cos/exp/sqrt` | Integer Taylor series and `isqrt`, 60-bit internal precision; error ≈ 2–3 × 10⁻¹⁰ |
| t += 0.016 per frame | t = n · 0.016 · speed, exact |
| Ψ_T harmonic weighting in float | Exact: multiply by lcm(1..K)/k, divide once |

## The five v2 fixes, and the formal statement each implements

| # | v1 behavior | v2 fix | Formal statement |
|---|---|---|---|
| 1 | ω scaled twice: 2·ω_k², i.e. 10.77 at density 12 | Scaled once, giving 4.64 at density 12 | Definition 1.2: R_i at density k uses angular frequency ω·ω_k, with ω_k = 1 + (k−1)δ |
| 2 | R9 recursion input is always 0 | R9 receives \|Ψ_k(t−1)\|, the density's previous output | R9(t) = min( R9_base(t) + 0.15·\|Ψ_k(t−1)\|, 4 ) |
| 3 | SHA-256 over the last 512 \|Ψ\| values at 4 decimals; no key, no states | `attach_hasher(keys)` feeds every frame (\|Ψ_T\| as a Q32 integer plus the 108-trit state) into the q216d_crypto keyed chain | Section 7 v2.1, Definitions 7.3–7.4 |
| 4 | Dim-5 stability frozen at its random start | S₅ is the density readout: S₅(t) = (1/8) Σ_{d≠5} S_d(t) | Theorem 4.2 (dim 5 is a computable function of the other dimensions), applied to its stability as well as its state |
| 5 | Compassion accumulator increments but is never used | Exposed as an auxiliary output (`Thruster.compassion`) and included in the v2 reproducibility fingerprint; it stays out of Ψ | Section 2, R6: Cₙ = Cₙ₋₁ + ΔC is an auxiliary output, not an integration term |

**Why fix 4 is a readout instead of Definition 4.1.** I tried applying the stability equation (Definition 4.1) to dimension 5 first. Signal drain outweighs recovery in that equation, and other dimensions are rescued by the +0.55 post-flip boost. Dimension 5 never auto-flips, so it sank to the 0.02 floor and stayed there, which effectively switched off its R5 contribution. The readout keeps it alive (range 0.11–0.91, mean 0.39 over 3,000 steps). It also matches the formalization's own statement that dimension 5 is the readout of the density's state of being.

**Boundedness still holds.** With fix 2, R9 is capped at 4, so every term remains bounded and Theorem 5.1 is unchanged. The feedback weight is 0.15 × stability × α_dyn, which is below 1, so the recursion cannot run away.

## Measured effect (seed 216, 1,000 steps)

| | v1 | v2 |
|---|---|---|
| Effective ω, density 12 | 10.765 | **4.640** (formalization value) |
| Largest R9 feedback input | 0 | 1.61 |
| Dim-5 stability range, density 1 | 0.945 (frozen) | 0.16 – 0.91 |
| Compassion C | unused | 13.78 |
| Mean / peak \|Ψ_T\| | 0.755 / 4.44 | 0.694 / 4.51 |
| Total flips | 1,442 | 1,269 |

## Verification

| Test | Result |
|---|---|
| v1 mode, seed 216, 300 steps | `f18a865aa4ee50d75290d06a6fbb0d890fa9340d885b25b36b92c3d34bb5915d`, the same as before |
| v1 mode on Kaggle (December 1, 2026) | Identical fingerprint, keyed fingerprint and float-vs-integer comparison; crypto 22/22 |
| v1 mode vs float port of v1, 2,000 steps | Largest difference 2.9 × 10⁻⁷; every flip decision identical |
| **v2 reference, seed 216, 300 steps** | `81d011b7ddf962b3ed1d86bd42d38ae33cc5c9062e9d5fe01cb562657e0c2aec`; must match on any machine |
| v2 keyed fingerprint (fix 3) | Repeatable; differs for another user |
| **v2 on Kaggle (December 1, 2026)** | **Identical:** v2 reference `81d011b7…0c2aec`, keyed fingerprint `f7e52c61…88cb4f`, fix-effect table to the last digit, v1 reference still `True`, crypto 22/22, float comparison identical |

## New finding (not changed): Θ₅ is almost never reached

Over 3,000 steps × 12 densities, dimension 5 was in MIRROR about 99% of the time. It changed state only 24 times, all early, while stabilities were still high from initialization. APP > 0.6 requires the VOID dimensions to average about S > 0.82, which the drain dynamics rarely allow. This is the formalization's open problem on calibrating Θ₅, and the data now shows Θ₅ = 0.60 is too high for these dynamics. Choosing a value is your call; a value near the typical APP range would make the observer seat active.

## Θ₅ calibration data (engine v2, December 1, 2026)

Script: `theta5_scan.py`. 6 seeds × 12 densities × 2,800 steps = 201,600 samples, with the first 200 steps dropped. The observer state does not feed back into Ψ or stability, so replaying the dim-5 rule offline with other thresholds is exact.

| | p10 | p25 | p50 | p75 | p90 | p99 | max |
|---|---|---|---|---|---|---|---|
| APP | −0.017 | 0.021 | 0.069 | 0.120 | 0.168 | 0.250 | 0.439 |
| VEP | −0.017 | 0.022 | 0.070 | 0.121 | 0.169 | 0.253 | 0.393 |

- **Θ₅ = 0.60 is never reached** after the start-up phase (0.00% of samples).
- **The return-to-mirror threshold (0.20) is a second problem.** Both pressures are below it 91% of the time, so even a lower Θ₅ alone leaves the seat in MIRROR more than 93% of the time.

Occupancy and switching rate for threshold pairs (Θ₅, return-to-mirror):

| Θ₅ | return | VOID-obs | VECTOR-obs | MIRROR | transitions per 1,000 density-steps |
|---|---|---|---|---|---|
| 0.60 | 0.20 | 0% | 0% | 100% | 0 |
| 0.25 | 0.10 | 5.4% | 6.4% | 88.2% | 5.2 |
| 0.25 | 0.05 | 11.3% | 11.6% | 77.1% | 4.2 |
| 0.20 | 0.10 | 12.5% | 12.8% | 74.7% | 15.6 |
| **0.20** | **0.07** | **16.8%** | **16.9%** | **66.3%** | **13.6** |
| 0.17 | 0.07 | 21.6% | 21.9% | 56.4% | 22.3 |
| 0.15 | 0.05 | 28.4% | 29.1% | 42.5% | 25.6 |

VOID and VECTOR stay balanced at every setting, which supports the APP/VEP symmetry. Choosing a pair is the author's decision. The table shows the trade-off between how often the observer takes a side and how often it switches.

**Structural note.** Dimension 5's observer state (VOID-obs, VECTOR-obs, MIRROR) is read-only. It changes the state trits that go into the fingerprint, but nothing in Ψ or in any stability, because dimension 5 always computes R5. If the observer is meant to act on the system, that coupling has to be defined.

## Usage

```python
from q216d_fixed import Thruster, seed_from_bytes
from q216d_crypto import UserKeys

keys = UserKeys.new("alice")
th = Thruster(seed_from_bytes(keys.dimension_key(1, 1)))   # v2 by default
th.attach_hasher(keys)
for _ in range(1000):
    th.update()
fingerprint = th.fingerprint()
print(th.compassion)
```
