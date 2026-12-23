# Q216D v3 | Checking sine and cosine together

Research record for Nicolas B. Quiroz, MD

## Finding

The circle identity detected faults that left matching copies in agreement. On the original broad test with equal changes on both matched sides it added 138 detections beyond the amplitude control. On a narrower test targeting all cosine copies where sine was present it added 978. It cannot establish a correct phase. Keep the original R2 semantics for this comparison.

| Fault | Visible / attempted | Group R2 and R3 | Add amplitude limits | Add circle identity | Repeat |
|---|---:|---:|---:|---:|---:|
| Random lane | 1034 / 1200 | 498 | 499 | 607 | 1034 |
| One matched side | 930 / 1085 | 825 | 825 | 844 | 930 |
| Both matched sides | 1066 / 1085 | 47 | 49 | 187 | 1066 |
| All cosines in a density with sine | 1111 / 1200 | 0 | 10 | 988 | 1111 |
| Joint phase shift | 1188 / 1200 | 0 | 0 | 0 | 1188 |
| Shared wrong generator | 1200 / 1200 | 0 | 0 | 0 | 0 |

Columns are cumulative except repeat. Repeat uses an unaffected execution for the injected signal faults. A shared formula bug in both executions would require a separate reference. All arms detected every tested isolated wrong generator, frozen output and disabled-noise case through the original base checks. The mirror-only arm caught zero equal paired faults. The original grouping, mirror and repeat counts were checked against strand.json.

## Why the check works

Default v3 uses unit amplitude. The prior poles determine which lanes use R2 or R3 (cosine) and R4 (sine). For a density with both, the ideal drains lie on a circle of radius B = round(0.035 × 2^32). The cap of 0.055 cannot bind for these clean unit-amplitude signals. The checker regenerates the noise from trusted previous generator state and reverses the stability update. Stability clipping gives an interval for each drain. Intersect duplicate intervals before checking the circle.

For nonnegative cosine and sine drain intervals [l,h] and [m,n], reject if l²+m² > (B+2)² or h²+n² < (B−2)². The amplitude control separately rejects lower bounds above B+1. The two-unit radial margin in fixed-point drain units allows for rounding. It is an engineering allowance validated on these runs, without a formal error bound for every trigonometric input. Phase rotation preserves the radius. Absolute drains also discard sign. This check does not reconstruct the phase, certify aggregate magnitudes or authenticate messages.

## Scope and independent test

Original seeds 1900–1907, 150 steps each. Both functions were present in 10,116 of 14,400 density-steps (70.25%). For the targeted test, choose one eligible density per frame and add +0.001 to every cosine signal before drain calculation. The negative control instead adds 0.001 radians to the phase of every active sine and cosine in the selected density. Only changes visible in poles, observer labels or stabilities enter the denominator. A lane's clipped stability can hide a change. Frames within one trajectory are correlated.

In a separate test on seeds 39000–39007 and different time offsets, select one of all 12 densities uniformly before checking eligibility. Of 1,200 draws, 1,125 had cosine, 1,062 changed the observed snapshot, and 773 of the changed cases had sine. Grouping caught 0, amplitude limits caught 17 and the combined checker caught 701. The circle criterion added 684 beyond bounds. This run changes both the trajectory set and the selection rule, so the difference in rates cannot be attributed to either alone. No false alarms on 2,400 clean steps across the two sets.

## Cost and reproduction

Dedicated serial timing over 1,200 clean steps in randomized method order gave medians of 378.35 µs for grouping, 386.95 µs with bounds, 391.00 µs with the circle, and 1,846.20 µs for a synchronized second engine update and snapshot comparison. The combined checker took 21.2% of that repeat time. The 12.65 µs increment over grouping is a difference of medians on one machine. Snapshot capture for the first engine, trusted storage, copying and persistence are excluded. Use timing_us.json for timing because the functional studies ran concurrently.

Use Python 3.11+ with assertions enabled. From the extracted directory run python circle.py, python holdout.py and python timing.py sequentially. No external packages required. The original engine and strand.json reference are included. Test code assumes a correct default v3 configuration, intact prior state, zero external boost and valid snapshot structures. No operational encryption code changed.
