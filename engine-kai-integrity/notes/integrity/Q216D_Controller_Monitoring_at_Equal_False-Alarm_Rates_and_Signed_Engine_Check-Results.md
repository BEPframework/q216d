# Q216D Controller Monitoring at Equal False-Alarm Rates, and the Signed Engine Check — Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Both run by Claude in the cloud workspace on Oren's unchanged code (control study and selective study). Scripts: `q216d_control_matched_fa.py`, `q216d_signed_check.py`.

## Part 1 — Controller monitors at equal false-alarm rates under random model error

**Design.** Each episode gives the monitor's model its own random error: confinement time × U(0.93, 1.07), actuator lag × U(0.8, 1.2), assumed sensor noise × U(0.8, 1.25). The plant itself is healthy and unchanged. Each monitor's threshold is set so that a target share of 200 clean calibration episodes (8 scenarios × 25) raises an alarm. Evaluation: 128 fresh episodes per fault (8 scenarios × 16 seeds) with fresh model errors.

**Target false-alarm rate 5%** (cell = caught after onset / caught within 1 s, out of 128; observed clean false alarms in the first column):

| Monitor | Clean false alarms | Sensor drift | Stuck sensor | Power fade | Command drift |
|---|---:|---:|---:|---:|---:|
| Conventional EMA | 7 | **98 / 37** | **128 / 76** | **128 / 35** | 7 / 4 |
| Raw innovation | 5 | 81 / 15 | 126 / 44 | 125 / 31 | 4 / 0 |
| CUSUM | 7 | 71 / 0 | 128 / 20 | 119 / 0 | 11 / 0 |
| Q216D mirror | 5 | 86 / 20 | 125 / 53 | 124 / 35 | 3 / 0 |
| Shuffled mirror | 5 | 86 / 19 | 125 / 53 | 124 / 35 | 4 / 0 |
| Unswitched bank | 6 | 85 / 18 | 126 / 50 | 125 / 34 | 5 / 0 |
| Plain blend a = 0.5 | 5 | 84 / 17 | 126 / 51 | 125 / 33 | 4 / 0 |
| Plain blend a = 0.1 | 5 | 89 / 20 | 126 / 54 | 125 / 36 | 4 / 0 |
| Plain blend a = 0.02 | 6 | 88 / 16 | 127 / 47 | 126 / 28 | 5 / 0 |

**Target false-alarm rate 1%:** EMA 92 / 30 on sensor drift, mirror 71 / 11, shuffled 64 / 11, plain blend a = 0.1 70 / 12; stuck sensor within 1 s: EMA 74, mirror 47, blends 44–47.

**Reading.**
- Once every monitor is held to the same false-alarm rate under model uncertainty, conventional EMA detects best. The mirror monitor's earlier "robustness" was its higher threshold, not better discrimination.
- Mirror, shuffled mirror, the unswitched bank and plain one-filter blends are tied within noise. The mirror pairing contributes nothing measurable.
- No model-based monitor catches corrupted commands; duplicate execution does (96 of 96 in Oren's study).
- **The controller question is closed: no Q216D advantage.**

## Part 2 — Closing the sign-flip blind spot in the selective engine check

**Change.** The snapshot gains each dimension's signed signal, each density's (re, im, mag) and the thruster (re, im, mag). The new check keeps Oren's aligned selective check and adds:
1. each signal's fixed-point drain must lie in the drain interval the checker already infers from the stabilities;
2. cheap lanes (R2–R5, R7, including the observer's R5) are compared, with sign, to an independent float computation (largest honest error 2.1 units in Q32; tolerance 16); expensive lanes get range checks (R1, R6, R8, R9 ≥ 0; R1 ≤ 1, R8 ≤ 2, R9 ≤ 4; R9 ≥ 0 follows from its terms, which sum to at least 0.34);
3. each density's (re, im, mag) and the thruster's harmonic aggregate are recomputed exactly.

**Results** (engine v3, 8 seeds × 150 steps; large-clock frames from 4 more seeds):

| Fault | Changed output | Old check caught | Signed check caught |
|---|---:|---:|---:|
| Clean frames (false alarms) | — | 0 / 1,200 | **0 / 1,200** |
| Clean, large clock offsets | — | 0 / 600 | **0 / 600** |
| Sign flip on R3 or R4 | 1,200 | 0 | **1,200** |
| Observer R5 + 0.001 | 1,200 | 0 | **1,200** |
| Sign flip on an expensive lane | 1,183 | 0 | **1,183** |
| +0.001 on an expensive lane | 1,200 | 429 | 636 |
| +0.001 on any lane | 1,200 | 749 | 903 |
| Density re reported +1 | 1,200 | 0 | 1,200 |
| Thruster magnitude reported +1 | 1,200 | 0 | 1,200 |
| One signal's sign reported wrong | 1,200 | 0 | 1,200 |

Cost (median, Python reference): old check 425 µs, signed check 905 µs, full recompute 1,574 µs (signed ≈ 57% of a recompute; the drain loop is duplicated and could be merged).

**Reading.** Every sign flip and every reported-value inconsistency is now caught, with no false alarms. What remains is the known limit of selective recomputation: a small wrong value in an expensive lane (R1 Mandelbrot, R6, R8, R9) that is self-consistent with its drain can only be caught by recomputing that lane.
