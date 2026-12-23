# Q216D Integrity Engine Prototype — Reproduction and Notes

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's package `Q216D_Integrity_Engine.zip` (`integrity.py`, `run_integrity.py`, `holdout_integrity.py`, `mixer.py`, `README_Integrity.md`). All three scripts were rerun unchanged in the Claude cloud workspace (Python 3.13; Oren used 3.14). The engine is byte-identical to the project copy.

## Reproduction

Every count in `integrity.json`, `holdout_integrity.json` and `mixer.json` matches Oren's; only the timings and the Python version string differ.

| Engine fault (300 each) | Prior selective | Signed | Strict |
|---|---:|---:|---:|
| R3/R4 sign reversal | 0 | 300 | 300 |
| R5 + 0.001 | 0 | 300 | 300 |
| R5 + one fixed-point unit | 0 | 0 | 300 |
| Different legal R1 escape count | 121 | 121 | 300 |
| R6, R8 or R9 + 0.001 | 71 | 300 | 300 |
| Final magnitude + 100 units | 0 | 300 | 300 |
| Same wrong generator on both paths | 0 | 0 | 0 (120 / 120 with a separate generator record) |

False alarms: 0 in 1,800 honest frames. Timing (median µs, this machine / Oren's): final-only 5.4 / 4.6; prior selective 465 / 469; signed 729 / 742; strict 1,143 / 1,190; second engine update 1,799 / 1,897. Signed ≈ 40% and strict ≈ 64% of a second update.

## Notes

- **The new modes read internal values** (signals, grouped terms, density outputs, generator progress, final result), not just the snapshot. That access is a large part of the gain, and it raises the cost: strict mode is about two thirds of a recompute.
- **Strict mode is not independent everywhere.** For close R5 disagreements it falls back on the engine's own R5 routine, and it recomputes R1's Mandelbrot iteration (a second implementation of the same algorithm). Shared-code faults in those paths would not be caught.
- **The separate generator record** caught the shared-wrong-generator fault (120 / 120). It is an in-memory variable here; it needs protected, rollback-resistant storage to mean anything in deployment.

## The outside workload (96-channel complex mixer)

Reproduced exactly: the signed total check catches phase, sign and total faults (2,000 / 2,000 each) and misses swapped channels and equal-and-opposite errors; adding an index-weighted sum catches those; neither catches a 1, −2, 1 pattern or a shared wrong angle.

- **This check is ABFT.** The signed total is the classic sum checksum, and the index-weighted sum is the classic weighted checksum. The pattern of hits and misses is the textbook one: two checksums detect any single error, and some multiple errors (such as 1, −2, 1) cancel in both.
- **The workload is too cheap for checking to pay.** Rotating 96 numbers is one multiply each, the same order of work as any checksum. On this machine full recomputation took 5.5 µs against 3.4 µs for the signed check and 14.6 µs for the weighted one (Oren: 14.0, 6.3, 38.2). ABFT pays off where the work is much larger than the check: matrix multiply (n³ work, n² check) and FFT (n log n work, n check, for example through Parseval's energy identity, the general form of the circle invariant).
- **So this test shows the principle transfers, but not a Q216D advantage.** A fair outside test needs an expensive workload, the published ABFT check as the baseline, and a Q216D dual-representation variant at the same cost.

## Suggested outside test

Workload: FFT or matrix multiply, size large enough that the check costs much less than the work. Baselines: no check, standard ABFT checksums (for FFT, a linear checksum plus Parseval), full recompute. Candidate: a VOID/VECTOR version that computes the same quantity in two paired representations designed to share as little code as possible (for FFT, for example, a decimation-in-time path paired with a decimation-in-frequency path checked on a few output bins). Measure single and multiple faults, false alarms and cost.
