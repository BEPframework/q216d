# Can one density remember a pulse?

Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | Research study prepared with ChatGPT (Oren)

## Primary outcome

The standard Q216D pairing did not pass the prespecified test. It ranked first at tick 129. Its advantage over switching disabled was small and its advantage over one alternative matching was uncertain. No performance conclusion about every possible pairing follows.

| Arm | Mean accuracy | With pole bits | Standard minus arm, percentage points (paired 95% interval) |
|---|---:|---:|---:|
| Standard Q216D | 54.60% | 54.92% | Reference |
| Switching off, restoration retained | 53.62% | 53.62% | +0.98 [0.45, 1.53] |
| Alternative matching | 54.11% | 54.46% | +0.49 [−0.04, 1.05] |
| Plain reset | 52.80% | 52.80% | +1.80 [1.21, 2.41] |

Each score averages delays 10, 20, 40 and 80, with equal weight. Figures are rounded separately. The required margin was two percentage points against every comparator with positive lower confidence limits. None of the three observed margins reached two points. These intervals resample test histories, not training sets or clock times.

## Trace versus usable information

| Delay in updates | Standard accuracy | Exact stability difference somewhere in the paired runs |
|---:|---:|---:|
| 0 | 69.07% | 100% |
| 1 | 67.07% | 100% |
| 5 | 61.55% | 100% |
| 10 | 59.01% | 100% |
| 20 | 55.30% | 99.95% |
| 40 | 52.98% | 98.39% |
| 80 | 51.10% | 87.06% |
| 120 | 50.24% | 73.83% |

Knowing both trajectories can expose a residual difference as small as one Q32 unit. A reader sees one state and has to infer whether a pulse occurred. At 120 updates that reader was near the 50% chance level. This cannot rule out information available to a different decoder. Adding pole bits improved mean accuracy by just 0.32 percentage points in the standard arm. No measure of adaptation was tested.

## Implementation and audit

Read Protocol.md for the design recorded locally before scoring (SHA-256 5f28cdf37a8f787cab6f80e8a8d612ab90416f9500647e0298b8cfc54fa387d0). This was not a public preregistration. The standard arm uses the v3 equations for density 1 with matched PCG64 inputs. This differs from the default SplitMix64 stream. Other densities are unnecessary for this question because no inter-density input enters this update. All trials begin at step zero. The pulse affects all eight ordinary lanes in the selected density. A reader is fitted separately for each delay and arm using only the training half. Chance is 50% by construction. The four arms share the same random inputs within a run.

The vectorized simulation keeps the stabilities, poles, signed weights, observer contribution and R9 magnitude feedback. It omits unused counters and the central observer's categorical label, which does not change R5 or any ordinary lane. For the three engine-derived arms it checks every tick of one history and its pulsed twin against the scalar engine methods with the corresponding pairing. In the fixed arm the reference selects Rj under both poles so restoration remains active. The plain comparator uses a constant 0.022 drain and no representation bank. This is a simple baseline, not an optimized alternative.

## Reproduction

Use Python 3.10+ and NumPy (run used 2.4.4). Run in a fresh folder with no replication subdirectory. Running python replicate.py without arguments re-fits and re-scores the supplied primary snapshots, with no engine needed. The primary states.npz arrays have axes [lag, pulse absent/present, history, feature]. The first eight features are raw Q32 stabilities, the remaining eight are pole bits. All raw states are simulated.

To regenerate everything run python replicate.py PATH_TO_q216d_fixed.py using SHA-256 b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b. The engine is in this repository at engine-kai-integrity/oren-studies/integrity_checks/q216d_fixed.py. The script compares parsed results with the supplied JSON. The four extra pulse times are exploratory follow-ups after seeing tick 129. Their PCG64 seeds equal 2161205 plus the pulse tick. The run starts at step zero, so changing the pulse time also changes warm-up duration. Do not interpret the comparison as an isolated effect of phase.


## Pulse timing follow-up

| Pulse step | Standard | Fixed | Shuffled | Plain | Pass |
|---|---:|---:|---:|---:|---|
| 129 | 54.60% | 53.62% | 54.11% | 52.80% | False |
| 154 | 55.01% | 54.33% | 55.13% | 52.69% | False |
| 178 | 54.94% | 54.35% | 54.69% | 52.49% | False |
| 203 | 55.51% | 54.22% | 54.56% | 52.78% | False |
| 227 | 55.13% | 54.62% | 55.04% | 52.75% | False |

Standard switching beat fixed and plain at all five times. The alternative matching beat standard at step 154. No timing passed the full rule. The observed switching gain appears small and more repeatable than any specific advantage of the mirror pairing.
