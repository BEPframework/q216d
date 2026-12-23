# Q216D Recurrent Mirror Gate — Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 9, 2026*

Source: a NumPy script (`q216d_causal_observer` and `q216d_neuralese_safety` are imported but were not provided) and its full JSON output, which Nico supplied. Settings: 5 seeds, 500 agent steps, 240 episodes, noise sd 0.12, 24 samples, event at sample 8, window 6. I read all of the code and output; I did not rerun it.

**Setup.** VOID and VECTOR are two noisy measurements of the *same* message, so they are redundant views. VECTOR is stored inverted and mirrored, and is flipped back before comparison. The mirror state relaxes toward the shared mean (an EMA, gain 0.35; spectral radius 0.65, or 0.59 with damping). A gate refuses updates when the two views disagree beyond a threshold calibrated on noise alone (99.5% quantile). There are two gates: "pressure" uses |mean difference| per density (dim-5-style), and "mirror" uses the RMS difference per density. "Temporal" also accumulates the residual over time.

## Results (means over 5 seeds; wrong choice = receiver's choice in the 6-sample event window)

| Method | Ordinary noise: false flags | One-view fault: flagged / wrong | Equal-pressure scramble: flagged / wrong | Genuine update: wrong (lag) | Both views falsely agree: wrong |
|---|---|---|---|---|---|
| Instant mean | 0% | 0% / 50.1% | 0% / 5.7% | 0.0% | 100% |
| Plain EMA | 0% | 0% / 6.6% | 0% / 0.07% | 17.5% | 82.5% |
| Pressure-gated | 0.6% | 9.2% / 5.0% | 0.6% / 0.07% | 17.7% | 82.3% |
| Mirror-gated | 0.4% | 44.7% / 1.4% | 100% / 0% | 17.6% | 82.4% |
| Mirror-gated, damped | 0.4% | 44.7% / 9.3% | 100% / 0% | 16.8% | 83.2% |
| Mirror + temporal | 0.5% | 87.2% / 0.0% | 100% / 0% | 17.7% | 82.3% |

Mirror + temporal with trusted-source verification released 82.0% of the genuine-update window and 17.5% of the false-agreement window, with 0 wrong releases in every scenario.

## Reading

- **This is the clearest positive result for the mirror so far: as a consistency monitor between two redundant views, not as a readout.** Comparing the views (after flipping VECTOR back) and gating updates on their disagreement cut one-view faults from 50% wrong (instant mean) to 1.4% (mirror gate) and to 0% (mirror + temporal).
- **The dim-5-style pressure gate is blind to rearrangements.** A scramble that keeps each density's mean was flagged 0.6% of the time by pressure (the false-alarm rate) and 100% by the mirror RMS gate. This matches A2: the sum discards structure, and the full mirror comparison keeps it.
- **There is a responsiveness cost.** Every smoothed method lags a genuine change by about two samples (about 17.6% wrong in the window, against 0% for the instant mean).
- **A shared error is invisible to the mirror.** When both views agree on the wrong thing, every method fails (82–100% wrong). Only an independent trusted source catches it, and the verification step here uses the simulator's truth, so its 0 wrong releases are guaranteed by the design rather than earned.
- **No control yet shows that the Q216D layout matters.** Comparing two redundant views and gating on their residual is standard fault detection: dual redundancy, or innovation gating in sensor fusion. Inverting, mirroring and then un-mirroring cancels out. The missing controls are a global RMS gate (no densities) and an RMS gate over random groups of 8. Per-density max-RMS may help by localising faults, but that is untested.

## Next

To claim a Q216D-specific benefit, rerun with the two controls above, plus a fault confined to one density, where grouping should matter most. Running it needs `q216d_causal_observer.py` and `q216d_neuralese_safety.py`.
