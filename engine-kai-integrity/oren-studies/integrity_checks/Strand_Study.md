# Q216D v3 | Can paired dimensions verify a transition?

Research record for Nicolas B. Quiroz, MD. The experiment uses the supplied fixed-point engine, default v3 settings, 12 densities, and zero external boost. It evaluates accidental software faults in a local simulation. It makes no encryption-strength claim.

## The independent calculation

Starting with trusted previous poles, observer labels, stabilities and a 64-bit pre-step generator state, the checker generates the engine's expected random draws using an indexed implementation of SplitMix64. It does not call the engine's RNG, update routines, fixed-point helpers or signal equations. It reconstructs each stability before its flip restoration and checks whether the flip decision agrees with the appropriate draw. It also recomputes the observer label and the mean stability of the other eight dimensions.

Let B be previous stability plus recovery and the regenerated noise. Let y be reported stability with any flip restoration removed. The engine computes y by clipping B minus a nonnegative signal drain to [0.02, 1]. The checker therefore infers the feasible drain interval, intersected with [0, 0.055]. For an interior y, the only candidate is B−y. At the lower clamp the drain is at least B−y. At the upper clamp it is at most B−y. All arithmetic uses the engine's fixed-point rounding. An empty interval rejects the transition.

Within a density, if dimensions d and 10−d held opposite poles before the step, they used the same representation and the same density inputs. Their feasible drain intervals must intersect. This is the mirror check. Same-pole dimensions generally use different signals. The test does not assume a universal identity between R1 and R9, for example. It checks a necessary relationship, without independently computing the true signal.

## Controls and fault protocol

The base arm tests each dimension separately. The mirror arm adds the intersection requirement. The group arm indexes by active representation directly. These rules are equivalent because a given representation can be selected only by its own VOID dimension and the complementary VECTOR dimension. The harness asserts agreement on every comparison. The alias arm additionally groups R2 and R3, since this engine implements both with the identical cosine formula. Remove that optimization if either formula changes. Repeat executes a second copy of the same engine and compares all reported poles, observer labels and stabilities. It does not validate the aggregate magnitude, the full hidden state, or the next RNG state.

Eight seeds from 1900 to 1907 contribute 150 consecutive checkpoints each. Faults start from the same clean checkpoint. Noise is disabled on one step, or the generator state is XORed with a seeded random 64-bit mask. In the shared condition the same incorrect generator state is supplied to the checker and a second execution. Frozen output returns the previous snapshot. Signal tests add 0.001 in Q32 units inside the engine before the drain is calculated, either to a uniformly sampled nonobserver lane or to one or both sides of a randomly selected matching pair. Matching pairs were available on 1,085 steps. Cases with unchanged observable output are excluded from detection denominators. They can still have changed hidden or aggregate outputs.

## Counts caught among changed snapshots

| Fault | Changed / attempts | Base | Mirror | Group | Group with R2/R3 | Repeat |
|---|---:|---:|---:|---:|---:|---:|
| Noise disabled | 1200 / 1200 | 1200 | 1200 | 1200 | 1200 | 1200 |
| Wrong generator | 1200 / 1200 | 1200 | 1200 | 1200 | 1200 | 1200 |
| Frozen frame | 1200 / 1200 | 1200 | 1200 | 1200 | 1200 | 1200 |
| Random lane | 1034 / 1200 | 0 | 416 | 416 | 498 | 1034 |
| One matched side | 930 / 1085 | 0 | 822 | 822 | 825 | 930 |
| Both matched sides | 1066 / 1085 | 0 | 0 | 0 | 47 | 1066 |
| Shared wrong generator | 1200 / 1200 | 0 | 0 | 0 | 0 | 0 |

No clean alarms in 1,200 steps. Repeated steps within a seed are correlated. Targeted pair cases intentionally select eligible pairs and do not estimate general coverage. The first three rows benefit from trusted random draws. The mirror rule adds discrimination specifically when a single signal path diverges. Equal changes on both paths preserve agreement. The stronger R2/R3 control can sometimes compare against a third path.

## Cost and interpretation

Median clean-check times in microseconds were 340.10 for base, 338.65 for mirror, 332.80 for direct grouping, 330.80 for grouping with R2/R3, and 1,621.05 for repeat. The mirror check took 20.9% of the second execution's time. It cannot replace full execution when exact signal validation is required. Its advantage over the base check is extra fault coverage. Direct grouping matches that coverage and the cosine-aware variant improves it on this engine.

## Scope and reproduction

Run python strand.py in the extracted directory with assertions enabled. The standard library is sufficient. The generated strand.json records each count, engine hash and median clean-check times. Timings exclude copying, fault generation, acquiring trusted inputs, and persistence. The checker reads prepared snapshots. Repeat includes generating its result snapshot and comparing it. Measurement order is fixed. Small timing differences between checkers should not be interpreted as speed rankings.

The inverse test requires access to an intact earlier state. A compact reference can retain 96 ordinary Q32 stabilities in 33 bits each including the upper endpoint, 116 bits for the labels and 64 generator bits, or 3,348 bits before metadata. This is a sufficient theoretical packing for this check, not measured Python RAM. The harness passes the 12 prior observer stabilities too. It does not protect that state against rollback. The checker and engine share the model specification, version assumptions and machine. A second implementation given the same wrong seed has no independent evidence that the seed is wrong. No changes were made to KAI's encryption or signing code.
