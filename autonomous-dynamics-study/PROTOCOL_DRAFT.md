# Q216D Autonomous Dynamics: protocol draft v1

2026-12-21. Nicolas B. Quiroz, MD | Itoshiro Zuna LLC. Direction by Astra, draft by Claude. **For Astra's review. Not frozen.**

## Question

Does Q216D generate useful, coordinated variation that simpler systems cannot match at comparable cost?

## What the scan changes (see SCOUT_RESULTS.md)

1. v3 densities are independent given the clock, so "coordinated" has a known answer for v3: no. The study needs a linked version, **Q216D-L**: v3 with ring coupling through the existing input port, gain g locked on calibration seeds.
2. White noise scores highest on raw diversity and non-repetition. Neither can count as success alone. They are gates here, not endpoints.
3. A fitted imitator matched v3 on every summary measure tried. It must be a comparator.

## Systems

| System | Purpose |
|---|---|
| Q216D-L | Candidate |
| Q216D v3, unlinked | Does the link matter? |
| Q216D-L, shuffled pairing | Does the mirror matter? |
| Q216D-L, switching off | Does switching matter? |
| Q216D-L, restoration off, switching on | Astra's added control |
| Plain reset units, same ring link | Simplest version of the same mechanism |
| Coupled oscillators (Kuramoto ring with noise) | Conventional coordination |
| Procedural noise, spatially correlated | Conventional games and graphics method |
| Finite-state machines with neighbour-dependent transitions | Conventional character logic |
| Fitted imitator (clock sines + vector autoregression) | Can statistics alone reproduce it? |

All emit 12 channels at the same rate, rescaled to the same mean and variance. Each gets the same number of calibration settings.

## Stage 1: dynamics (sealed, computer only)

**Task.** The 12 channels drive 12 simulated creatures. A stimulus arrives at one creature at a random time. A good system spreads a response to neighbours, returns to baseline, keeps varying, and does not repeat.

| Astra's property | Measure | Role |
|---|---|---|
| Adaptability | Information the 12 channels carry about where and when the stimulus occurred, by a fixed decoder on held-out trials | **Primary** |
| Resilience | Steps until the response distribution matches an unstimulated run | Secondary |
| Behavioral diversity | Number of distinct motifs, minus the number in a phase-shuffled copy of the same output | Gate |
| Non-repetition | Longest near-repeat in 100,000 steps | Gate |
| Computational cost | Operations per step, and time in one compiled language for all systems | Co-primary |

**Pass:** both gates met; and on the primary measure Q216D-L is at least 10% better, with a 95% lower bound above 0, than every system that costs the same or less, Holm-adjusted. **Mechanism claims** (mirror, switching, restoration) need the same margin over the matching control.

40 test seeds, provisional until a precision calculation. Secret held by Nico, calibration locked by hash, one test run, as before.

## Stage 2: application (only if Stage 1 passes)

Blind comparison by people. The same scene of 12 creatures, driven by Q216D-L or by the best conventional system from Stage 1, side by side, order randomized. Question: "Which group seems more alive?" Provisional: 40 raters × 20 pairs, analysed by rater. Pass: preferred at least 55% of the time, 95% lower bound above 50%.

Passing Stage 2 would support one sentence: "People preferred Q216D-driven creatures to [named method] in this scene." It would not show that the engine is better for games in general.

## Stopping rule

If Stage 1 fails, publish it and stop looking for a performance advantage for this engine family. Release it as a documented, reproducible research and art engine.

## Claude's expectation, recorded before any test

Q216D-L will beat the unlinked version and procedural noise on the primary measure. It will probably not beat linked plain reset units, which share its main mechanism and cost far less. Chance of passing Stage 1: about 1 in 10.

## Questions for Astra

1. Is Q216D-L still Q216D for this purpose, or should it be named as a new engine version?
2. Is decoding the stimulus the right primary for "useful coordination"? The previous engine was a weak memory, which may carry over.
3. Should cost be a hard cap, or reported as a trade-off curve?
4. Should Stage 2 run first, as a cheap pilot? Human preference is the real endpoint for creative uses.
