# Q216D v3 | Stability restoration under normal operation

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | Research follow-up prepared with ChatGPT (Oren)

## Main result

With the clock and noise active, restoration increased the range in all 192 matched windows with switching on and all 192 with switching off. With restoration enabled, switching increased 90 ranges and decreased 102. The median paired change was -0.00681. The main conclusion holds under both ways of assigning draws. Restoration dominates this measure. Removing both mechanisms leaves appreciable variation under the normal clock and noise settings.

The original engine reached a range of 0.546292 for seed 219, density 1, steps 1001 to 1500 inclusive. The earlier measured minimum near 0.57 should be quoted only with its original sampling period and window definition.

## Question and design

Does the frozen-clock result persist at speed 1 and noise amplitude 0.12? Both experiments use the December fixed-point v3 implementation. For seeds 216–219, discard the first 500 updates and record four consecutive nonoverlapping 500-step windows per density. The statistic is max minus min of the stored density magnitude in a window, expressed in Q32 units divided by 2^32. The 192 ranges per condition share histories and are not independent replications. The earlier 20,000-step runs have different observation windows.

We keep the threshold and probability gate. After a successful gate we selectively undo the pole switch, the +0.55 restoration, both or neither before accumulation. Undoing the increment is exact since a pre-restoration stability below 0.22 plus 0.55 cannot saturate. With switches disabled each lane stays at its starting pole. This controls both representation choice and the old-signal/new-weight effect of a flip. It does not isolate mirror pairing from other ways to assign representations.

1. **Original draw order.** The intact arm uses the unmodified engine. The intervention arms retain conditional random calls, so after different stability histories the streams can fall out of alignment.
2. **Matched draws.** A separate experiment reserves one noise and one gate draw per ordinary lane per step, discarding the gate draw when unused. The same seed now assigns the same noise and gate inputs to each lane and time across all four conditions. This changes the original stream allocation even in the intact arm.

See Results.md for the comparisons. Range alone cannot measure spectral content, which signals are active, fault tolerance, or the informational value of switching. A difference between two medians and a median of paired differences are separate statistics.

## Revised probability bound

Use independent uniform Q32 draws, as in the written v5 theorem. Fix one density and one of its designated 27-step opportunities. Define E by the following conditions.

* All 216 ordinary noise draws are below 1/8 of the raw scale.
* Updates 1–12 and 14–26 have no successful flips. Step 13 flips exactly the lanes currently on high labels. Step 27 flips all eight ordinary lanes.

Only the gate **outcomes** are required. This allows more draw values than the narrower sufficient intervals in the original script. As before, thirteen constrained updates suffice to reach the floor before the gate. The exact gate probability at the floor is p = 273316101 / 4294967296. It is maximal there because the gate probability increases monotonically as stability drops, with rounding preserving order. When there is no gate, the probability of avoiding a flip is one.

In 25 suppression steps the 200 conditional nonflip probabilities are at least 1−p. At the floor on step 13 each prescribed gate outcome has probability at least p because 1−p > p. At step 27 each required success has probability p. Multiplication of sequential conditional lower bounds works even if the gate history changes. For the upper bound discard all gate restrictions except the final eight, whose conditional probabilities cannot exceed p. Thus for any starting history,

    2^(-731) < 8^(-216) (1−p)^200 p^16 ≤ Pr(E | past)
             ≤ 8^(-216) p^8 < 2^(-679).

bounds.py checks both inequalities with exact rational arithmetic. These bounds concern E only. Other paths may also give a jump above 1.11. The older 2^(-1512) was a valid lower bound, not a probability estimate. The recurrence argument in the v5 manuscript still applies to this event under independent draws. Neither bound estimates the deterministic SplitMix64 frequency or the probability of a general 500-step range.

## Scope of the archive review

The supplied v5 archive lists seven default Lean targets. The six earlier Lean sources match v4 and Swing.lean matches the previous study byte-for-byte. The three new result JSON files match after parsing. The supplied build report records a successful Lean 4.24.0 build. No local Lean build was available for this review. Swing.lean uses a table of literal endpoints and assumes recurring visits in its final theorem. The engine, clock and stochastic arguments are separate written steps. The dimension-5 observer does not undergo the flip gate. The flip recurrence statement applies to the 96 ordinary lanes.

The lower stability floor alone does not prove a deterministic variation bound impossible. That question remains open for the seeded engine. Nor does a frozen clock imply all stabilities decay to their floor. In the prior frozen, noiseless, both-disabled arm, 72 of 96 ordinary lanes were at the floor at the final observation in each seed.

## Research context

Stochastic threshold firing and event-triggered increments of dynamical variables have established precedents. These examples motivate comparisons and do not establish priority for an exact Q216D configuration.

* Gerstner, Kistler, Naud and Paninski, Neuronal Dynamics, [section 9.1, Escape noise](https://neuronaldynamics.epfl.ch/online/Ch9.S1.html).
* Same authors, [section 6.1, Adaptive exponential integrate-and-fire model](https://neuronaldynamics.epfl.ch/online/Ch6.S1.html).

## Reproduction

Use Python 3.10+ with assertions enabled. Scripts check the engine SHA-256 b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b. The engine is not distributed here. Run in a fresh extracted copy to preserve original outputs.

    python bounds.py
    python normal.py PATH_TO_q216d_fixed.py
    python aligned.py PATH_TO_q216d_fixed.py
    python summarize.py

The normal and aligned JSON files contain the raw integer window ranges per seed in block order, with density 1 through 12 inside each block. Only bounds.py and summarize.py can be run without the engine.

