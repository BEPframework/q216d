# Q216D Pulse Memory Study — Reproduction and Decoder Check

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's `Q216D_Pulse_Memory.zip` (Protocol.md fixed before scoring, pulse.py, score.py, timing.py, replicate.py, states.npz, five results files). **Reproduced by Claude on December 14, 2026.**

## Reproduction
- Rescoring from the supplied snapshots: results.json identical.
- Full regeneration from the unmodified engine (vectorized simulation checked every tick against the engine's own update for one history and its pulsed twin): results.json and time154/178/203/227.json all identical.

## Result (pulse at step 129; mean accuracy over delays 10, 20, 40, 80; chance 50%)

| Version | Linear (Oren) | + pole bits | Neural net (Claude) | Boosted trees (Claude) |
|---|---:|---:|---:|---:|
| Standard Q216D | 54.60% | 54.92% | 53.77% | 52.75% |
| Switching off (each lane keeps its first label) | 53.62% | 53.62% | 52.83% | 52.11% |
| Alternative pairing | 54.11% | 54.46% | 53.55% | 52.35% |
| Plain reset model | 52.80% | 52.80% | 52.17% | 51.26% |

The prespecified pass rule (≥ 2 points over every competitor) failed at all five pulse times. Standard beat switching-off and plain reset at all five times, and the alternative pairing at four of five (paired intervals in the results files; vs alternative pairing the lower bound includes zero at 129 and the margin is negative at 154).

## Claude's checks on interpretation
1. **Nonlinear decoders read less, not more.** A 64-64 neural network and gradient-boosted trees (stabilities + pole bits, same train/test split) scored below the linear reader in every version. With 4,096 training snapshots the signal looks small and nearly linear; nonlinear decoding is unlikely to close the gap at this data size.
2. **"States still differ" is not hidden information.** The paired runs share random inputs, so the fraction still differing measures how long the two coupled paths take to merge. By the coupling inequality it is an upper bound on how well any decoder could distinguish pulse from no pulse (at delay 120: accuracy ≤ 0.5 + 0.5 × 0.738 ≈ 87%), not evidence of retrievable memory.
3. **The leftover differences are not tiny.** Where paths still differ, the largest lane difference stays about 0.10–0.12 (the pulse size), but one stability varies by about 0.25 across histories, so the shift is buried in ordinary variation.
4. **The switching-off arm changes more than switching.** Each lane stays on its first label, so R1 and R2 lanes contribute nothing for the whole run and the set of active formulas differs. The ~1-point "switching benefit" mixes switching with that change in active formulas.

## Reading
Q216D keeps a weak, short memory of a single pulse (about 59% at 10 steps, near chance by 80). Standard switching gives a small, repeatable edge over switching-off and a plain reset model, and no reliable edge over an alternative pairing. The mirror pairing itself is again not shown to matter.
