# Q216D: a layered state architecture with a reproducible engine, proofs and controlled tests

**Nicolas Brian Quiroz** · Independent Researcher · ORCID 0009-0003-8431-0048

**Technical report, version 1, December 2026. Not peer reviewed.** DOI: [10.5281/zenodo.25575706](https://doi.org/10.5281/zenodo.25575706)

## Abstract

Q216D is a layered state architecture, independently conceived and designed by the author. It is built from 12 densities of 9 dimensions, each with two opposite poles, joined at a central mirror that acts as an observer. This report introduces the architecture and gives its full definition, a working engine, mathematical proofs and a program of controlled tests, with the code and results.

The main results are these. The engine is reproducible: the current version gave identical fingerprints on two different computers. Its state stays within fixed bounds, and this and several other properties are proved, in part by machine in Lean 4. Its state responds to an input signal, with error about 25% to 31% lower than three input controls. Its activity is sustained by a stability reset, which raised variation in all 192 windows tested. Its observer carries real information: links guided by the correct observers were more selective about the changes they passed on than links guided by the wrong ones. And in a synthetic fault test, grouping by density detected 98.6% of single-density faults, compared with 91.6% for the strongest tested detector that ignored the layout.

The tests also mark the limits. As a reservoir computer, the engine's error was 4.9 times that of a standard network. The mirror encoding gave no measured benefit, and the fault advantage reversed when faults were scattered. Simpler rules matched or beat Q216D in our tests of prediction, control and containment. We found no task on which the full engine beats a conventional method, and we claim none. We report these results in full so that others can build on what works.

## 1. What this report contributes

1. **An architecture.** A complete definition of Q216D: its poles, dimensions, nine representations, mirror, densities and thrusters (section 2).
2. **A reproducible engine.** Integer arithmetic and a seeded generator, so that the same seed gives the same run (section 3).
3. **Proofs.** Bounds on stability and output, a protected period after each switch, an exact count of the mirror codes, and a sustained-variation theorem. Parts are machine-checked in Lean 4 (section 3).
4. **An explanation of its dynamics.** Controlled removal of each mechanism shows which one keeps the engine active (section 4).
5. **A test program with controls.** Prediction, memory, linked densities, control, readability, fault detection and experimental cryptography. Each result is reported whether or not it favoured the design (sections 5 to 8).
6. **Open materials.** Code, saved results and a script that checks the main figures (section 11).

A companion preprint covers three training rules for language models that came out of this project ([Quiroz 2026](https://doi.org/10.5281/zenodo.25541591)). Those experiments do not use the Q216D structure and are not repeated here.

## 2. What Q216D is

**Structure.** A *dimension* is a pair of functions, one for the VOID pole and one for the VECTOR pole. Only one pole is active at a time. A *density* is nine dimensions. A *thruster* is twelve densities, each running at a slightly higher frequency than the last (multiplier 1 + 0.12(k − 1) for density k). Twelve densities of nine dimensions with two poles give 216 pole slots. Nine representations fill these slots, each at twelve frequencies and on both poles.

**Representations.** Nine functions, R1 to R9, supply the signals. Each has its own role:

| | Representation | In the design |
|---|---|---|
| R1 | Mandelbrot Iteration | Escape count of a fractal iteration |
| R2 | Complex Wave | The full wave Z = x + iy, with a cosine part and a sine part |
| R3 | Wave Function (Harmonic Oscillation) | The real wave A·cos(ωt + φ) |
| R4 | Fractal Time (Sinusoidal) | The sine wave A·sin(ωt + φ). R3 and R4 together span the full oscillation |
| R5 | Observer Intention (Damped Quantum Wave) | A damped wave, where the observer stabilizes the wave |
| R6 | Mutual Information | An entropy term |
| R7 | Entanglement Entropy | Entropy of an entangled pair |
| R8 | Logarithmic Spiral with Golden Ratio | A golden-ratio spiral |
| R9 | Universal Integration | Combines the others, with bounded feedback |

**The mirror.** The map d → 10 − d has one fixed point, d = 5. Dimension 5 therefore carries the same function on both poles. In the engine it acts as an observer: its stability is the average of the other eight, and it takes one of three labels depending on how strongly each pole is represented.

**Dynamics.** Every dimension has a stability between 0.02 and 1. Strong signals drain it. Noise moves it. When it falls below 0.22, the dimension may switch poles. The probability grows with the depth below the threshold: it is 0.07 × (0.22 − s)/0.22, so 3.5% per step at s = 0.11 and about 6.4% at the floor. A switch raises stability by 0.55. The density's output is the magnitude of a weighted sum of its signals, scaled by their stabilities and rotated by a phase.

**Three facts about the implementation.**

- **R2 is simplified.** R2 and R3 are different representations. R2 is the full complex wave, with two parts, and R3 is a single real wave. The engine works with one number per signal, so the code keeps only the cosine part of R2, and that number equals R3. This is a limit of the current code and not of the design. In the engine, R2 affects a dimension's stability. It has no weight of its own in the output, as the design specifies for R1 and R2. The one exception is the step where a dimension switches away from R1 or R2 (next point): that signal is then weighted once under the new representation. An engine that carries both parts of R2 has not been tested.
- On a step where a dimension switches, its signal is computed under the old pole and weighted under the new one.
- In the unlinked engine, no density reads another density's state. But all densities draw from one random stream, and whether a draw happens depends on the state. A disturbance in one density can therefore shift the random numbers the others receive. With that single stream, a pulse to one density changed the others in 100% of 240 trials. With random numbers fixed for each dimension, it changed them in none. Tests of influence between densities must use fixed draws.

## 3. The engine and what is proved about it

The engine uses integer (Q32 fixed-point) arithmetic and a seeded generator. We compared fingerprints for seed 216:

| Engine version | Steps | Computers with identical fingerprints |
|---|---|---|
| v1 and v2 | 300 | Cloud workspace; Kaggle |
| v2 and v3 (current) | 300 and 3,000 | Cloud workspace (Intel Xeon, Python 3.13); a Linux virtual machine on a Windows PC (Intel Core Ultra 9, Python 3.10) |

Both of the computers in the second row use x86-64 processors. We have not tested the current version on other processor types. The rest of this report uses v3 unless it says otherwise.

The proofs cover:

| Statement | Basis |
|---|---|
| Four mirror pairs give 256 labelled assignments and 81 distinct unordered codes, reached by 1, 2, 4, 8 or 16 assignments (16, 32, 24, 8 and 1 codes) | Machine-checked in Lean 4 |
| Stability stays between 0.02 and 1. After a switch, the same dimension cannot switch in the next two updates | Machine-checked for the arithmetic model, assuming no negative external boost. It does not carry over to the linked version in section 5.3, where the boost can be negative |
| Density output stays below 7, and the feedback term below 2.64 | Conditional: a Lean proof that takes the initial state and engine bounds established outside Lean |
| With independent uniform random draws, each density's output jumps by more than 1.11 infinitely often, with probability 1 | Written proof; Lean checks parts. It does not apply to the engine's deterministic generator, and the constructed events are far too rare to explain ordinary activity |

The Lean files describe an arithmetic model of the engine. The match between that model and the Python code was checked by reading and by a validation run (384,000 updates, no violations), not by a verified translation. The Lean files, written proofs, build log and validation record are in the folder `formal/q216d_mirror/` of the public release, version 0.1.0 ([10.5281/zenodo.25515341](https://doi.org/10.5281/zenodo.25515341)).

**Reuse.** Because mirrored dimensions often evaluate the same function, sharing results cut signal evaluations from 259,200 to 180,491 in one timed test, with all 2,560 compared states identical. The median time saved was about 15%. The saving has a price: once a result is shared, comparing the two copies can no longer reveal an error in it.

## 4. What drives the engine's activity

We measured how much each density's output varied within 500-step windows (192 windows, matched random draws).

| Pole switching | Stability reset (+0.55) | Median range |
|---|---|---|
| On | On | 0.865 |
| Off | On | 0.876 |
| On | Off | 0.334 |
| Off | Off | 0.311 |

The reset raised the range in all 192 windows, with switching on or off. With the reset on, switching raised it in 90 windows and lowered it in 102. So the reset was the main contributor to the measured variation. It is not the only one: with the reset and switching both off, the clock and noise still gave a median range of 0.311. Threshold-and-reset systems are well studied, for example in models of spiking neurons ([Gerstner 2014](https://doi.org/10.1017/cbo9781107447615)).

## 5. Tests of usefulness

### 5.1 Reservoir computing

A reservoir computer feeds a signal into a fixed dynamic system and trains only a simple readout ([Jaeger 2004](https://doi.org/10.1126/science.1091277)). We froze the design, the pass rules and the settings before drawing 40 test seeds. The task was NARMA-10, a standard test that needs memory of about ten steps ([Atiya 2000](https://doi.org/10.1109/72.846741)). Lower error is better.

| System | Error (NRMSE) |
|---|---|
| Standard echo state network, 360 units | 0.146 |
| Standard echo state network, 108 units | 0.282 |
| Q216D, shared input to all lanes | 0.699 |
| Plain reset units (no Q216D signals) | 0.700 |
| Q216D, switching and reset both off | 0.707 |
| Q216D, switching off | 0.711 |
| **Q216D, full engine** | **0.717** |
| Q216D, shuffled mirror pairing | 0.717 |
| Q216D, reset off | 0.738 |
| Readout given the current input only | 0.952 |
| Q216D with the wrong input | 0.956 |
| Q216D with no input | 1.045 |

- **Passed:** the engine responds to its input. Its error was about 25% to 31% lower than that of the three input controls.
- **Failed:** it is not competitive. Its error was 4.9 times that of the 360-unit network, which has the same readout width. A 108-unit network also beat it.
- **Not tested:** whether its own mechanisms give an advantage. The rules allowed that test only if the main comparison passed, and it did not. The rows for pairing, switching, reset and shared input are descriptive only. They do not prove that the mechanisms have no effect.

Results on the secondary tasks were also weak. On delayed parity, Q216D scored 49.8%, which is chance, against 100% for the 360-unit network. Predicting the Mackey–Glass series 20 steps ahead, its error was 0.578, against 0.516 for a linear model and 0.048 for the 360-unit network.

A linear readout recovered little of the input history. Total linear capacity was 0.67, against 32.3 for the 360-unit network. This is a thresholded predictive form of the capacity measure of [Dambre 2012](https://doi.org/10.1038/srep00514), not the squared-correlation form. This means the history is hard to recover with a linear readout. It does not show that the history is gone.

By our own account, the first sealed run crashed while summarising, saved no result and was not inspected. The hashes cannot prove that. We reran it with the same seeds and settings. One exported prediction file was wrong for three seeds and was reconstructed; the scores were not affected.

### 5.2 Memory of a single pulse

We asked whether a small pulse to one density could be decoded from its state 10 to 80 steps later. The rule, fixed in advance, required a lead of 2 percentage points over every alternative. Chance is 50%.

| Version | Mean accuracy |
|---|---|
| Standard Q216D | 54.60% |
| Alternative pairing | 54.11% |
| Switching off | 53.62% |
| Plain reset model | 52.80% |

The rule was not met at the main timing or at four others. At one of those timings (step 154) the alternative pairing scored higher than the standard one, 55.13% against 55.01%. A small effect of switching is possible. No special role for the mirror pairing was shown. A full rebuild from the engine on 22 December matched the saved results at all five timings.

### 5.3 Linked densities (exploratory)

We then linked neighbouring densities so that they could influence each other. The first comparison had no frozen rule and no held-out test. All runs used fixed random draws for each dimension. We define *spread* as the neighbours' average response divided by the response of the disturbed density, over a 100-step pulse and the next 100 steps (pulse size 8, link gain 40).

| System, neighbours linked in a ring | Spread |
|---|---|
| Linear units | 0.469 |
| Q216D, reset off | 0.462 |
| Plain reset units | 0.446 |
| **Q216D** | **0.442** |
| Q216D, switching off | 0.397 |

More spread is not necessarily better. A disturbance in Q216D faded with distance and fell below 10% of its peak about 31 steps after the pulse, against 24 for plain reset units. Plain reset units showed similar spread at lower measured cost. We did not run an equivalence test. Switching raised spread slightly.

When the only links were between mirror pairs, spread was 0.756, against 0.758 for random pairs.

When links were stronger between densities whose observers agreed, disturbances spread less (0.364) than when the wrong observers were used (0.432). We followed this up with one more question. Can a link rule contain a disturbance in a single density, and still pass on a change that two neighbours share? We wrote the measures and the rule before running 1,920 paired trials. *Selectivity* is the response to a shared change divided by twice the response to a single one, so higher is better.

| Link rule | Single (lower is better) | Shared (higher is better) | Selectivity |
|---|---|---|---|
| Q216D, plain links | 0.440 | 0.754 | 0.857 |
| Q216D, observers of the wrong densities | 0.391 | 0.660 | 0.844 |
| **Q216D, observer rule** | 0.326 | 0.653 | **1.000** |
| Q216D, stability-difference rule | 0.277 | 0.588 | 1.061 |
| Q216D, median of self and neighbours | 0.256 | 0.698 | 1.361 |
| Plain reset units, plain links | 0.445 | 0.787 | 0.885 |
| Plain reset units, stability-difference rule | 0.270 | 0.615 | 1.137 |
| Plain reset units, median of self and neighbours | 0.224 | 0.756 | 1.691 |

The observer carries real information: its rule beat the wrong-observer control. But its 95% interval (0.986 to 1.014) includes 1.0, which is roughly what a purely proportional response would give. So we have not shown that it favours shared changes beyond that reference. Two simpler rules beat it, and both worked better on plain reset units than on Q216D. We tested one ring, one link strength and one pulse size.

### 5.4 Control

A small controller and a fault monitor borrowed the paired layout. They ran on a simplified simulated plant and did not use the full engine.

**Controller.** Against a standard controller, the median ratio of tracking errors was 1.000058. In an exploratory second round against a matched simple filter it was 0.999249. There the paired controller tracked better in 23 of 40 settings, and was no worse on both tracking and command variation in 15 of 40. These figures come from the study's written report; the raw tracking data are not in the archive.

**Fault monitor.** Every monitor was calibrated to the same 5% false-alarm target, then tested on 128 new episodes per fault.

| Monitor | False alarms on clean episodes | Sensor drift caught within 1 s | Command drift caught eventually |
|---|---|---|---|
| Moving average | 7 | 37 | 7 |
| Mirror pairing | 5 | 20 | 3 |
| Shuffled pairing | 5 | 19 | 4 |
| Cumulative sum | 7 | 0 | 11 |

The moving average led on several measures, but no monitor was best on all of them. Mirror and shuffled pairing gave similar results. Nothing here validates a controller for real equipment.

## 6. Tests of readability

Language models and groups of agents pass information as vectors. We tested whether storing or sending those vectors in the Q216D layout makes them easier to read.

| Test | Result |
|---|---|
| Storing hidden states of Qwen2.5-0.5B | Close reconstruction, not exact (held-out R² 0.9965 and 0.9929 at two layers) |
| Reading them from dimension 5 | Failed. It beat random slices of the same size on at most 1 of 5 seeds; the rule required 4 |
| Two layers as the two mirrored views | Incomplete. Only 2 of 5 seeds were archived. The main mirror score missed its threshold both times (0.597 against 0.610, and 0.596 against 0.611, for predicting correct answers). The full run and the exact outcome of every rule are not available |
| Messages between three agents | Failed. A plain channel of the same size had similar observed accuracy (0.957, against 0.951) and was easier for an outsider to read (0.651, against 0.563) |
| A learned observer | Failed. Shuffled groups scored 0.798 and a plain dense layer 0.891, against 0.765 for Q216D groups |
| Attractors in the mirror state | None clearly improved readability. A Lorenz system gave slightly better error warnings (0.662, against 0.650) but lower readability (0.443, against 0.482) |
| Pairing a language model's layers as a double helix | Failed twice. Alone: AUC 0.667, against 0.707 for the 95th percentile of random pairings. Added to the model's own confidence (0.745): 0.747, against 0.752 |

In the learned-observer study, messages did become fully readable when agents were *trained* to keep each attribute in its own slot. Q216D slots and shuffled slots both reached 100%. The training did the work, not the layout.

**Conclusion.** With the probes we tested, nothing here supports the claim that Q216D makes internal model states readable.

## 7. Finding faults by comparing two views

This is the one test the layout passed. It is a test of *grouping*, not of the mirror.

**Setup.** A message of 192 values came from a random encoder, without the engine's dynamics. It was stored as two noisy views, the second one inverted and mirrored. To compare them, the second view was turned back and subtracted from the first. We then planted faults in one view. Each detector's alarm threshold was calibrated on clean trials to a 0.5% false-alarm target. The Q216D detector splits the 192 differences into 24 groups of 8 values, one group per pole of each density. It computes the root-mean-square difference in each group, and its score is the largest of the 24. The pass rule, fixed before the run, required it to beat the whole-message detector and the best of 20 random groupings on at least 4 of 5 seeds for two faults. It won on 5 of 5 for both. The single-value detector was an extra comparison. Values are means over 5 seeds with 20,000 trials per fault.

| Fault in one view | Q216D groups | Whole message | Single values | Best random grouping |
|---|---|---|---|---|
| Entire message replaced | 1.000 | 1.000 | 1.000 | 1.000 |
| One density replaced | **0.986** | 0.909 | 0.916 | 0.867 |
| One pole group shuffled (8 values) | **0.817** | 0.416 | 0.637 | 0.527 |
| Every group shuffled | 1.000 | 1.000 | 1.000 | 1.000 |
| 16 values replaced at random places | 0.848 | 0.908 | **0.915** | 0.859 |
| Small uniform drift (+0.04) | 0.010 | **0.025** | 0.008 | 0.012 |
| Same error in both views | 0.005 | 0.006 | 0.005 | not run |

**The mirror encoding gave no measured benefit.** Turning the second view back cancels the inversion and reversal exactly. We removed that step and ran the whole test again with the same seeds. All 240 detection and location rates were identical. This control was added after review, on 22 December.

**Why grouping works.** A detector gathers evidence best when its groups match the way faults occur. We planted faults along the density boundaries, and the detector used the same boundaries. The results support matching a detector's groups to the fault boundaries. Other detection methods that use those boundaries may do as well. The advantage reversed when the damage was scattered. A small uniform drift was nearly invisible to every detector, and the Q216D groups did worse than the whole-message detector. When both views were wrong in the same way, alarm rates stayed near the false-alarm target.

**Finding the location.** The group with the largest residual can also name the damaged density. Only the Q216D groups were scored for this, so we cannot compare methods. A diagnostic added after review scored detection and location on the same observation:

| Fault | Alarm | Alarm and right density | Right density, given an alarm |
|---|---|---|---|
| One density replaced | 98.61% | 98.60% | 99.99% |
| One pole group shuffled | 81.66% | 81.56% | 99.88% |

These location figures are exploratory. They were not part of the original rule.

**Refusing updates when two views disagree.** In a related test, a receiver had to choose an object while one or both views went wrong. Values are the share of wrong choices.

| Situation | Average of the views | Plain smoothing | Smoothing with a mirror gate |
|---|---|---|---|
| One view faulty | 50.1% | 6.6% | 1.4% |
| Genuine change | 0.0% | 17.5% | 17.6% |
| Both views falsely agree | 100% | 82.5% | 82.4% |

The gate raised a flag in 44.7% of the one-view cases. It helped with one-view faults, slowed the response to genuine changes, and did not help when both views agreed on something false. This test had no control for the layout, so it says nothing about Q216D's grouping.

**Checking the engine's own computation.** Mirrored dimensions that compute the same function must agree. A checker that uses this, together with a partial recomputation, took about 21% of the time of a full recomputation. The partial recomputation alone already accounts for that cost.

| Fault | Caught by the mirror check | Caught by full recomputation |
|---|---|---|
| Random signal fault | 416 of 1,034 | 1,034 |
| One side of a matched pair | 822 of 930 | 930 |
| Both sides equally | 0 of 1,066 | 1,066 |
| Wrong random generator shared by both runs | 0 of 1,200 | 0 |
| No fault (false alarms) | 0 of 1,200 | 0 |

The counts include only faults that changed the output. Grouping dimensions by the function they compute, without using the mirror, gave the same counts.

**Relation to known methods.** Comparing redundant signals is standard fault detection ([Willsky 1976](https://doi.org/10.1016/0005-1098%2876%2990041-8)), and building checks into the shape of a computation is algorithm-based fault tolerance ([Huang 1984](https://doi.org/10.1109/TC.1984.1676475)). For exact digital copies, compare them directly when a trusted reference is available. Comparing two views by group is useful only when they differ by noise.

## 8. KAI: experimental cryptography

We also built experimental cryptographic code on the Q216D state layout.

> **Do not use this code to protect real data.** It has had no independent security review. We have shown no security advantage, and we make no claim of stronger encryption or of resistance to quantum computers.

**Guard for encrypted records.** We added checks based on the Q216D rules to a standard authenticated-encryption design. In seven simulated network attacks the standard design already accepted no bad records, so the guard added nothing. When the verifier's memory was rolled back and no trusted counter was available, every version accepted every replayed record, with or without the guard. For one kind of simulated computation fault, an illegal pole switch with all codes recomputed, the design with the guard accepted 29.2% of the bad records and the standard design accepted 100% (2,000 trials). A rerun on 22 December gave the same figure.

**KAI-01, a hash function.** The design, code and internal analysis notes are included for the record. No one outside the project has checked them, and this report makes no security claim from them. A separate paper and outside cryptanalysis would be needed before anyone could evaluate it.

## 9. What the results support

**Established**

- Q216D is a fully defined architecture with a reproducible engine.
- Its stability is bounded, and several other properties are proved.
- Its state carries information about its input.
- Its activity is sustained mainly by a drain-and-reset cycle.
- Its observer carries information about disturbances: links guided by the correct observers were more selective than links guided by the wrong ones.
- In a synthetic test, grouping by density helps detect faults that were planted along density boundaries.

**Tested and not supported**

- That mirror pairing or mirror encoding improves computation, memory, control or fault detection.
- That the layout makes model states readable without training for it.
- That the engine is a competitive reservoir computer.
- That Q216D strengthens encryption.
- That observer-based links control disturbances better than simple rules.

**Open**

- Do faults in any real stored or transmitted state follow densities?
- Does an engine that carries the full complex R2 behave differently?
- Do people prefer motion driven by Q216D, for example in games or animation?

## 10. Limitations

- **One engine and few input routes.** The engine simplifies R2 and R6 to R9, so these results apply to this engine and not to every possible version of the design. Other ways of feeding a signal in might behave differently.
- **Small and synthetic.** The language model had 0.5 billion parameters, most messages were synthetic, and the plant was simulated.
- **Different levels of evidence.** Only the reservoir study was sealed with hash commitments, and it was not publicly preregistered. Several others fixed a pass rule before scoring. The linked-density work was exploratory.
- **Many tests, one positive layout result.** The fault test used planted faults that matched the detector's groups. It needs repeating on real states.
- **No outside replication.** All reruns, including the review by ChatGPT, were done within the project.

## 11. Data and code

This report is released with version 0.2.0 of https://github.com/BEPframework/q216d. What is available differs by study:

| Study | Code | Saved results | Limits |
|---|---|---|---|
| Reservoir | Yes | Yes | One prediction file reconstructed for 3 of 40 seeds |
| Restoration, pairing counts, engine checks | Yes | Yes | None known |
| Pulse memory | Yes | Yes | State snapshots (about 11 MB per timing) left out; the script rebuilds them |
| Linked densities | Yes | Yes | Exploratory |
| Fault monitor, gate, observer, messages, attractors, hidden states | Yes | Yes | None known |
| Control monitor | Yes | Yes | Simulated plant |
| Controller | Controller only, not the comparison script | Written report only | Raw tracking data not archived |
| Two-layer mirror | Yes | Printed output for 2 of 5 seeds | Incomplete |
| Double helix on a language model | Yes | Dated note only | The 40 random draws were not saved |
| Guard for encrypted records | Yes | Yes, from the 22 December rerun | Raw data of the first run not archived |
| KAI-01 | Yes | Partly | Not independently reviewed |
| Proofs | In version 0.1.0 | In version 0.1.0 | Link to the engine not formally verified |

The script `report/verify_report_numbers.py` checks selected figures against the saved result files. It does not check the proofs, the timings or the studies that have only notes.

## 12. Statement on AI assistance

Nicolas Brian Quiroz conceived Q216D and designed its whole structure, including its dimensions, poles, representations, mirror, densities and thrusters. He directed the work, ran the cloud GPU experiments and made the final decisions. Claude (Anthropic) assisted with implementation, CPU experiments, internal reproductions, analysis and drafting. ChatGPT (OpenAI, referred to in project records as Oren and Astra) contributed study designs and controls, code, mathematical arguments and Lean formalizations, and reviewed the results. ChatGPT also reconstructed three reservoir prediction vectors and reran the synthetic fault monitor. These checks were internal to the project. The author is responsible for the contents.

## References

- Atiya, A. F., and Parlos, A. G. (2000). New results on recurrent network training: unifying the algorithms and accelerating convergence. *IEEE Transactions on Neural Networks*. https://doi.org/10.1109/72.846741
- Dambre, J., Verstraeten, D., Schrauwen, B., and Massar, S. (2012). Information processing capacity of dynamical systems. *Scientific Reports*. https://doi.org/10.1038/srep00514
- Gerstner, W., Kistler, W. M., Naud, R., and Paninski, L. (2014). *Neuronal Dynamics: From Single Neurons to Networks and Models of Cognition*. Cambridge University Press. https://doi.org/10.1017/cbo9781107447615
- Huang, K.-H., and Abraham, J. A. (1984). Algorithm-based fault tolerance for matrix operations. *IEEE Transactions on Computers*. https://doi.org/10.1109/TC.1984.1676475
- Jaeger, H., and Haas, H. (2004). Harnessing nonlinearity: predicting chaotic systems and saving energy in wireless communication. *Science*. https://doi.org/10.1126/science.1091277
- Quiroz, N. B. (2026). Cue-free training and a facts-only answer stage for hint-resistant reasoning in 7B language models: mixed results against untuned baselines. *Zenodo*. https://doi.org/10.5281/zenodo.25541591
- Willsky, A. S. (1976). A survey of design methods for failure detection in dynamic systems. *Automatica*. https://doi.org/10.1016/0005-1098(76)90041-8
