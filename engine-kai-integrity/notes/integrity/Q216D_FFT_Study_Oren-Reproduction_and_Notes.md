# Q216D FFT Study — Reproduction and Notes

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Source: Oren's `Q216D_FFT_Study.zip` (fft_study.py, fft_holdout.py, FFT_Study.md, two JSON files). **Reproduced by Claude on December 14, 2026** (cloud workspace, Python 3.13, NumPy 2.5). Code reviewed first: plain NumPy, no network, writes only its own JSON.

## Reproduction status

| Script | Detection counts vs Oren's JSON |
|---|---|
| fft_study.py, 4,096 and 65,536 points | Identical |
| fft_holdout.py, both sizes | Identical |

All methods accepted every clean case in both runs.

## Timing (65,536 points, median µs)

| Check | Oren | Here |
|---|---:|---:|
| Sum + energy | 98 | 166 |
| Weighted checksum | 141 | 257 |
| Weighted + energy | 197 | 365 |
| Paired (fast, 1/16 of bins) | 196 | 227 |
| Paired (manual DIF) | 353 | 401 |
| Full recompute + compare | 1,635 | 1,869 |

On this machine the fast paired check came out cheaper than weighted + energy, rather than tied. The weighted checksum alone caught everything weighted + energy caught, so the fair comparison is 257 µs vs 227 µs here: still near parity. Timing does not change any conclusion.

## The paired check is sampling, and its rates are exactly what sampling predicts

The paired check recomputes one residue class of output bins per frame (r = frame mod 16), that is 1/16 of the spectrum, by an independent decimation-in-frequency path. Inside the bins it checks, it catches every error. Outside them, it sees nothing. Its detection rate is therefore the chance that a fault touches a sampled bin:

| Fault (65,536 pts) | Paired caught | Predicted by 1/16 sampling |
|---|---:|---:|
| One bin | 23/320 = 7.2% | 6.25% |
| Two bins (swap or opposite) | 42/320 = 13.1% | 12.1% |
| Three adjacent bins | 54/320 = 16.9% | 17.6% |
| Eight-bin burst | 153/320 = 47.8% | 50% (8 of 16 residues) |
| Dense reflection (all bins) | 100% | 100% |
| Persistent error at bin 13 | 1 frame in 16 | 1 frame in 16 |

So the "exception" in the holdout, where paired caught constructed errors that the weighted checksum missed, is not a property of the mirror pairing. Any partial recomputation catches an error that touches the bins it checks, whatever the checksum's blind spots. A second random weight caught every one of those constructed errors (320/320 on each), at lower cost and with no sampling gap.

## Reading

- Conventional weighted checksums (with Parseval energy where wanted) win on ordinary faults at near-equal cost, as in the published FFT ABFT work Oren cites.
- The paired path is DIT checked by DIF on a rotating 1/16 subset: an established "selective recomputation" design. Its one real advantage is that, when it fires, it says which bins are wrong.
- No check can catch an error already in the shared input (0% for every method, including full recompute). That needs protection upstream.
- Combined with the matrix study: for linear transforms, the Q216D-inspired checks reduce to known techniques and show no advantage.

## Next

Nonlinear, stateful systems remain the open question. The benchmark must include the standard competitors for that setting: model-based residual checks (Kalman innovation monitoring), range and invariant assertions, and duplicate execution, at matched cost, with faults that persist and evolve over time. One control step from Nico's tokamak (TLTC) code is the recommended first case.
