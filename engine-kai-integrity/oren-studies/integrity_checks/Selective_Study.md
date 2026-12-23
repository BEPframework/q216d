# Q216D selective recomputation | Engine v3

Itoshiro Zuna LLC · Research notes · December 14, 2026

## Decision

Use the aligned mode for further snapshot tests. It caught every tested 0.001-radian shift that changed a snapshot, including 1,152 on separate seeds. The circle check alone missed every one. A common rotation preserves the sum of squared sine and cosine. The trusted clock supplies the missing expected angle.

This is evidence for computation fault detection. It does not establish stronger encryption, key secrecy, authentication or replay protection. Keep R2 and R3 grouped while v3 projects both to cosine.

## Primary results

Eight seeds 1900 through 1907 ran 150 steps each. Each fault starts from a clean checkpoint. Counts exclude faults that leave all trits and stabilities unchanged. The full comparison uses a second copy of the same engine. All prior circle counts matched the reference file.

| Fault | Attempts | Changed snapshots | Circle caught | Aligned caught | Repeat caught |
|---|---:|---:|---:|---:|---:|
| Joint phase shift | 1200 | 1188 | 0 | 1188 | 1188 |
| Cosine bias | 1200 | 1111 | 988 | 1111 | 1111 |
| Random lane | 1200 | 1034 | 607 | 740 | 1034 |
| One matched lane | 1085 | 930 | 844 | 859 | 930 |
| Both matched lanes | 1085 | 1066 | 187 | 331 | 1066 |
| Noise disabled | 1200 | 1200 | 1200 | 1200 | 1200 |
| Wrong generator on one path | 1200 | 1200 | 1200 | 1200 | 1200 |
| Frozen frame | 1200 | 1200 | 1200 | 1200 | 1200 |
| Shared wrong generator | 1200 | 1200 | 0 | 0 | 0 |

The main wave tests selected a density with both sine and cosine active. The bias adds 0.001 to all active cosine signals there. The phase test advances all active sine and cosine angles there by 0.001 radian. Both original tolerance settings matched aligned detection on these ordinary runs.

## Validation and timing

Seeds 39000 through 39007 used offsets 2, 9, 16, 23, 30, 37, 44 and 51. Each step sampled a density without requiring both components. The phase test ran when either was present. The seeds are separate, though some clock values overlap calibration. Trials along one trajectory are correlated.

| Holdout fault | Attempts | Changed | Circle caught | Aligned caught |
|---|---:|---:|---:|---:|
| Phase shift | 1179 | 1152 | 0 | 1152 |
| Cosine bias | 1125 | 1062 | 701 | 1062 |

Aligned false alarms were 0/1200 primary, 0/1200 holdout and 0/600 large-offset frames. These finite tests cannot guarantee zero future errors. Offsets 1000, 10000, 100000 and 1000000 were separate 150-step starts. They do not simulate a continuous million-step run.

Dedicated randomized-order medians over 1200 clean checks were 367.95 microseconds for circle, 399.20 for original, 402.40 for aligned and 1688.05 for a synchronized second update and snapshot comparison. Aligned added 34.45 microseconds over circle and took 23.8% of repeat time. Timing excludes deep copies, persistence and acquisition of the input snapshots. Use selective_time.json for this comparison. The fault harness records separate incidental timings.

## Implementation and calibration

The adapted checker requires trusted prior trits and stabilities, generator state, pre-step count and time offset, default parameters and zero external boost. It intersects allowed drain ranges for identical functions, checks the circle, then compares expected drains for R2/R3, R4 and R7. It uses Python math functions independently of the engine series. R1, R6, R8 and R9 retain indirect checks. R5 is the observer whose stability comes from the other lanes. Its scalar calibration is illustrative only.

For each representation we compared 14400 values across 12 densities, 150 steps and offsets 0 through 56 in increments of 8. One drain unit equals 2^-32. We rounded the largest active error up before validation. The supplied R7 argument used decimal 0.15 and gave a maximum error of 1.547 units. Matching the engine's rounded Q32 coefficient and product before calling sine reduced R7 error to 0.777. The largest remaining active error was 0.871 for R4. The resulting tolerances were 2 original and 1 aligned.

At large offsets, original R7 error reached 16240.05 units. The original formula rejected 600/600 honest frames at tolerance 2 and 466/600 at the proposed 16. Aligned R7 error stayed below 0.775. The one-unit tolerance is empirical and should be revalidated on other platforms or parameter sets. An initial integration run reused the clock counter for a sine bound. Its results were discarded and the corrected tests rerun.

## Where the snapshot loses information

Across four further seeds, reversing one R3 or R4 sign changed the thruster magnitude in 200/200 trials. Changing only R5 by 0.001 did the same in 200/200. All 400 snapshots stayed identical and passed. Absolute drain loses sign and the observer has no individual drain. Even a second engine comparing only those snapshots cannot distinguish these pairs.

The next experiment should independently predict signed contributions for the cheap lanes, including R5, and compare them with the values consumed by the aggregate. Test the final magnitude separately. A trusted generator reference remains necessary when both paths share the same incorrect state.

## Reproduce

Extract the ZIP, open its directory and run with Python 3 and assertions enabled. The scripts regenerate the JSON outputs. Keep a copy for comparison. The reported engine SHA-256 is recorded in selective.json.

```text
python calibrate.py
python selective_study.py
python validate_selective.py
python blindspots.py
python time_selective.py
```

Use check(old, new, seed, "aligned", n, t0) from selective_study.py for the corrected mode. The standalone helper defaults preserve the proposed behavior. Inputs must be well-formed engine snapshots. This research harness does not validate arbitrary external messages.
