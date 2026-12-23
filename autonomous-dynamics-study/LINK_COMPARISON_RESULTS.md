# Q216D-L: exploratory comparison of links between densities

2026-12-21. Nicolas B. Quiroz, MD | Itoshiro Zuna LLC. Proposed by Astra, built and run by Claude.

**Status: exploratory.** Development seeds, no frozen rule, no held-out test, many comparisons without correction.

## Setup

- **Link:** B_k = g × (average stability of linked densities − own stability), sent through the existing input port. Dividing by the number of links keeps total strength equal across wirings.
- **Disturbance:** a pulse (boost 2, 4 or 8 for 100 steps) to one density. Each trial is run with and without the pulse on **matched random draws**, one per lane and step.
- **480 paired trials per setting** (960 in the follow-up), g = 10, 40, 100, 160.
- **Code:** C port of the v3 update. It matched the unmodified engine's per-step stability and magnitude exactly in 10 runs of 1,500 steps, linked and unlinked (`test_linked.py`).
- **Simple comparators:** plain reset units with a constant drain set to match v3's mean stability; linear units matched to v3's mean, spread and 10-step autocorrelation.

"Spread" is the neighbours' average response divided by the disturbed density's response, over the pulse and the next 100 steps.

## 1. Astra's random-draw warning is correct

Unlinked v3, pulse on one density, 240 trials:

| Random draws | Trials where other densities changed | Mean absolute change in stability | Mean signed change |
|---|---|---|---|
| Native single stream | 100% | 0.094 | 0.0001 ± 0.0015 |
| Matched per lane | 0% | 0 | 0 |

The native stream creates false "communication" in every trial. Matched draws are required for any propagation claim.

## 2. Linking works, and simple units do the same

At g = 40:

| System (ring links) | Spread to neighbours [95% CI] | Two links away | Three or more | Neighbour correlation, stability |
|---|---|---|---|---|
| Q216D-L | 0.442 [0.437, 0.447] | 0.19 | 0.04 | 0.34 |
| Plain reset units | 0.446 [0.441, 0.450] | 0.19 | 0.04 | 0.36 |
| Linear units | 0.469 | 0.22 | 0.06 | 0.41 |
| No pole switching | 0.397 [0.392, 0.401] | 0.15 | 0.02 | 0.30 |
| No restoration | 0.462 [0.457, 0.467] | 0.20 | 0.04 | 0.40 |
| Shuffled lanes | 0.436 [0.431, 0.441] | 0.18 | 0.04 | 0.34 |

Q216D-L has the properties Astra listed: a disturbance spreads, fades with distance, scales with its size (disturbed density 0.026, 0.054, 0.113 for pulses 2, 4, 8), and falls below 10% of its peak about 31 steps after the pulse. Plain reset units match it at every g (0.217/0.217, 0.442/0.446, 0.592/0.590, 0.660/0.656) and recover in about 24 steps at g = 40.

Removing pole switching lowered spread at every g, by about 0.04. This is the one place switching did something. It brings the engine level with plain reset units, not above them.

## 3. Mirror links

| Wiring | g = 40 | g = 100 |
|---|---|---|
| Mirror pairs only | 0.756 | 0.886 |
| Random pairs only | 0.758 | 0.888 |
| Ring + mirror, Q216D | 0.367 | 0.528 |
| Ring + random, Q216D | 0.355 | 0.509 |
| Ring + mirror, plain reset | 0.367 | 0.524 |
| Ring + random, plain reset | 0.353 | 0.505 |
| Ring + mirror, linear | 0.399 | 0.564 |
| Ring + random, linear | 0.386 | 0.545 |

- Mirror pairs equal random pairs.
- Ring + mirror spreads slightly more than ring + random. The same gap appears in both simple systems, so it comes from the wiring shape, not from Q216D's dynamics.
- Two mirror pairs (1–12 and 6–7) are already ring neighbours, so ring + mirror adds 4 links. The random version also adds 4.

## 4. Observer-gated links

Links were 3 times stronger when the two densities' observers agreed, with the average strength held equal. The control used the observers of the wrong densities.

| g | Own observers | Wrong observers |
|---|---|---|
| 10 | 0.160 | 0.206 |
| 40 | 0.364 | 0.432 |
| 100 | 0.527 | 0.583 |
| 160 | 0.583 | 0.635 |

**The observer has a real effect, in the opposite direction from helping spread.** A disturbed density's observer tends to stop agreeing with its neighbours', which weakens the link and partly contains the disturbance. This is a lead, not a benefit: a gate on the plain difference in stability might do the same and has not been tested. At g = 160 the gated links overshoot (negative correlation), so that row is unreliable.

## 5. "Coordinated inside, individual outside"

Astra's observation reproduces: at g = 40, neighbour correlation is 0.34 in stability and 0.03 in magnitude. A simple readout gives the same thing from plain reset units:

| System, ring, g = 40 | Correlation of visible output | Neighbours' output response, relative to its normal spread |
|---|---|---|
| Q216D-L | 0.034 | 0.190 [0.179, 0.201] |
| Plain reset, plain readout | 0.221 | 0.214 [0.210, 0.218] |
| Plain reset, each unit at its own phase of one sine | 0.019 | 0.228 [0.217, 0.238] |

The separation comes from the readout (units with different signals), and a one-sine version does it slightly better.

## 6. Cost

Plain Python, from the first scan: engine 1,857 µs per step, 96 plain reset units 27 µs. In C with the engine's clock signals already computed, and so left out: 2.4 µs, 1.2 µs, and 0.2 µs for linear units.

## Conclusion

Connecting the densities gives Q216D collective behaviour it did not have. On every measure here, plain reset units with the same links match it at lower cost. Neither the mirror wiring nor the observer gate added an advantage.

**Not covered:** other coupling forms (pole-to-pole, signal-to-signal, delayed), other pulses, Kuramoto oscillators, state machines, and people's judgement of the result. Links can give a negative boost, so the Lean flip-separation result does not carry over to Q216D-L.
