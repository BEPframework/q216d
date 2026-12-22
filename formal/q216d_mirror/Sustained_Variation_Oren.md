# Sustained variation in Q216D v3

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | Research draft prepared with ChatGPT (Oren)

## A result for a stochastic version of the engine

Keep the December fixed-point v3 equations, unbounded integer clock, standard initialization, zero offset and boost, speed 1, sigma 0.12 and default parameters. Replace every random() call by an independent uniform integer in [0,U), U = 2^32. Write M_d(n) for the stored magnitude of density d divided by U.

**Claim.** With probability one, for each of the twelve densities there are infinitely many n with M_d(n) - M_d(n-1) > 1.11. Thus limsup M_d minus liminf M_d is at least 1.11. Each ordinary lane flips infinitely often in this model. Simultaneous jumps across densities are not asserted.

The conclusion is a written argument with finite calculations. The actual SplitMix64 stream is deterministic and the proof does not establish this guarantee for any seed of that generator. The finite construction below applies whenever the stated draws occur. It gives no useful waiting-time estimate, no prediction for a typical 500-step window and no claim about chaos.

## 1. Bring arbitrary histories to the same two readings

Fix one density. During 27 consecutive updates constrain each of its eight ordinary lanes to draw a noise input below U/8. Each noise input is the raw uniform draw before subtraction of U/2. Since multiplication rounds monotonically, noise is at most -347892352. The recovery term is at most 17179869 because x - x² ≤ 1/4 on [0,1], with one extra raw unit allowed before multiplying by gamma and the recovery coefficient. Drain is nonnegative. Thus before any restoration, each update either reaches the floor F = 85899346 or loses at least 330712483 units. Thirteen updates suffice from any stability at most U, including a lane just restored. The floor persists during such updates if no restoration occurs.

A flip succeeds at the floor whenever its draw is below U/16, since the threshold is 273316101. A draw at least U/8 prevents a flip at every stability. When the code makes no gate draw, no restriction is needed.

* Updates 1 through 12 suppress all flips.
* Update 13 reaches the floor before the gate. Flip exactly the lanes currently selecting a label greater than 5. This makes both lanes of each pair select its low label.
* Updates 14 through 26 suppress all flips. At update 26 every ordinary stability is F and so is the rounded observer mean. Each low label R1 through R4 occurs twice with the central R5 once.
* Update 27 forces all eight flips. Each lane and the observer now have stability F + 2362232013. The engine computes signals under the old labels and applies weights under the new labels. That detail is essential.

Only R1 to R5 supply signals at these two endpoints. No previous R9 magnitude, hidden signal history or pole assignment enters either reading. At update 26 the weights for R1 through R5 are (0,0,.30,.30,.30). At update 27 they are (.30,.20,.50,.50,.30). Each weight is its engine Q32 value. The observer label does not alter its active R5. Multiply each signal by stability, round, then multiply by weight and round. Count each of the first four results twice. For the signed sum T and each raw Q60 rotation coefficient a the projected coordinate is floor((Ta+2^27)/2^60). Take the integer square root of the sum of squared coordinates.

## 2. A finite clock calculation

For densities 1 through 12 choose update 27 to end respectively at steps

    219, 195, 176, 161, 148, 137, 127, 119, 112, 105, 100, 95.

These were selected by looking for the first step at least 27 with wave angle in [0.70,0.78] radians. The certificate evaluates the two endpoints directly. The minimum raw difference is 4807182875, greater than 1.11 U. See certificate.json for every input signal, sum, rotation and output. The construction also ran through the actual density update method with scripted draws for 256 pole configurations per density, starting at maximum ordinary stability. These 3072 tests gave the same minimum. They are controlled paths, not observations of naturally occurring events.

Let B be TWO_PI_G and R = 179907169505 the R5 period in Q32. A sufficient repeat spacing is P = U² B R. For frequency integer f and clock step D, adding P to n adds exactly U B R D f to the scaled Q32 time, since the first rounded multiplication shifts by an integer. Every Q32 multiplication of that time by a fixed integer coefficient then shifts by a multiple of B R. Consequently all reduced trigonometric arguments for R1 through R5 and the final rotation repeat after conversion to Q60. R1 computes its frequency coefficients before multiplying by time. Its deterministic escape calculation repeats from zero. R5's time remainder modulo R also repeats. This proves exact endpoint recurrence for the prescribed blocks without assuming that the whole state repeats. Other signals in earlier updates can vary freely within the stability argument. The certificate additionally checks the endpoints at offsets P, 2P and 1000000P.

## 3. Why the events recur under independent draws

For one density each of the 216 lane updates in a block asks for noise with probability 1/8 and, if needed, a gate outcome with conditional probability at least 1/16. The choice on update 13 can depend on the past. Unrestricted draws elsewhere and variable numbers of calls do not reduce these conditional probabilities under the independent model. Hence a block succeeds with conditional probability at least p = 2^(-1512) given any past. No independence of block outcomes is required.

For the disjoint opportunities ending at n + kP, the probability of missing the next j opportunities is at most (1-p)^j by iterated conditioning. This tends to zero from every starting opportunity. A countable union over possible last successes rules out finitely many successes almost surely. Intersect the twelve probability-one events. Every successful block contains a flip of every ordinary lane and a consecutive jump above 1.11. This proves the claim. P is only a sufficient spacing, and p is an extremely conservative bound. The argument cannot explain observed frequencies.

## 4. What drives fluctuations with the clock frozen?

Separate experiment with the original seeded generator. Speed and sigma both zero, four seeds 0 to 3, 500 warm-up steps, then four disjoint windows of 500 per density. Each entry summarizes 192 within-window ranges per condition. A gate can still use randomness when noise is zero.

| Pole switch | Stability restoration | Minimum | Median | Maximum |
|---|---|---:|---:|---:|
| On | On | .51234 | .65778 | .94270 |
| Off | On | .59744 | .70948 | .87620 |
| On | Off | .02549 | .02998 | .05976 |
| Off | Off | 0 | 1.64 × 10^-8 | .00003149 |

The intervention retains the original gate. When a gate succeeds it selectively undoes the switch, restoration or both before aggregation. The restoration cap never binds because .22 + .55 < 1. Gate schedules and subsequent random draws can diverge across conditions. These are comparisons of whole runs. Large variations persisted with restoration alone. Switching alone produced smaller fluctuations. With both disabled only 72 of 96 ordinary lanes per seed ended at the floor. At zero clock R4 has zero signal, for example. This experiment cannot establish which mechanism dominates with the clock running, whether the architecture is unique or how it compares with other systems. The proof above uses a different regime with positive noise amplitude and a running clock.

## Reproduction and scope

Use Python 3.10+ with assertions enabled and the q216d_fixed.py matching SHA-256 b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b. Source is not redistributed. Run in a fresh directory with the study files. Each script writes its corresponding JSON output, with experiment.py producing ablation.json.

    python certificate.py PATH_TO_q216d_fixed.py
    python witness.py PATH_TO_q216d_fixed.py
    python experiment.py PATH_TO_q216d_fixed.py

Swing.lean is an uncompiled partial draft for Lean 4.24.0. It addresses the thirteen-step inequality, twelve literal endpoint gaps and a conditional implication. It leaves the link to the engine, clock and probability outside Lean. Run lean Swing.lean to review it separately from the previously verified project. No publication or priority claim is made.

