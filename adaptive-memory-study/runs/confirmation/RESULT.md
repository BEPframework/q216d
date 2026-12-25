# Adaptive-memory study, design 1: result

Run 2026-12-20 (Pacific). Frozen design by Astra (ChatGPT), run by Claude, test secret held by Nicolas Brian Quiroz. Corrected 2026-12-20 after Astra's independent audit: the first version said the channel rule rejected every correction; it accepted every correction one event later.

- Calibration lock (SHA-256 of calibration/record.json): dab2b929ac5139d0064b414d38a4d6cc6607d1f84814f3456e5bf48bd123cf92
- Test secret commitment, given before calibration: 25b33140171dd367a37d5cd478c77bcac652a0778876f22a22ac91552a38dad1 (matched on release)
- Test record (SHA-256 of confirmation/record.json): 4a174ba99ebce004cc37759065295c8616a897bbd6bcb5ec3821b15569cd8b66
- 1,024 independent synthetic users per regime, every arm at its locked setting, run once.

## Decision under the frozen rules

**No pass, in either regime.** Primary pass: False. Structural pass: False.

Two reasons, both fixed before any result:
1. Calibration ineligibility: retrieval margin, hysteresis and the channel rule (v2) never reached 90% coverage with 80% acceptance of genuine corrections at any setting, so the protocol denies a pass.
2. No effect: full Q216D did not reduce false writes by 2 points against the selected comparator (plain reset).

## Main numbers, channel labels visible (primary regime)

"Accepted immediately" is the frozen measure: a genuine correction adopted on the event where it first appears. In this generator every genuine correction is repeated by the user on the next event, so the second column shows what happened after that confirmation.

| Arm | False writes | Corrections accepted immediately | Accepted after the repeat | Wrong answers | CPU s/stream | Stored bytes |
|---|---|---|---|---|---|---|
| Retrieval margin | 7.5% | 9.8% | 69.8% (30.2% never) | 12.6% | 0.003 | 897 |
| Hysteresis | 14.8% | 54.6% | 100% | 7.2% | 0.003 | 719 |
| Channel rule v2 | **0.0%** | 0.0% | **100%** | 5.1% | 0.005 | 2,374 |
| Full Q216D | 37.5% | 99.98% | 100% | 13.6% | 0.112 | 16,728 |
| Q216D, shuffled pairing | 37.5% | 100% | 100% | 13.6% | 0.107 | 16,728 |
| Q216D, fixed poles | 37.5% | 100% | 100% | 13.5% | 0.111 | 16,728 |
| Plain reset | 38.4% | 100% | 100% | 13.9% | 0.004 | 764 |

Full Q216D against plain reset: 3,072 against 3,144 false writes out of 8,192 targeted cases, a difference of 0.88 points (95% interval 0.70 to 1.07), below the 2-point minimum, at 31 times the CPU and 22 times the stored state. All 72 cases of the difference came from one attack type (pasted twice). Shuffled pairing and fixed poles gave 3,073 and 3,072. Both Q216D and plain reset adopted the false value in every repeated-claim, slow-drip and one-off case.

With channel labels hidden, the channel rule still accepted every correction after the repeat, but its false writes rose to 62.5% (5,120 of 8,192). Full Q216D, shuffled, fixed and plain reset wrote every false value.

## What it means

- The Q216D engine, as connected to memory decisions in this adapter, added no practically useful benefit over a plain decaying evidence counter, and mirror pairing and pole switching made no measurable difference.
- **The channel rule is the strongest arm here, with a cost in time.** With trusted channel labels it made zero false writes and accepted every genuine correction once the user confirmed it, with no wrong final records. Its cost is one event of delay: it answered with the old value on the first correction event (4,096 of its 4,152 wrong answers).
- That strength depends on the labels and on corrections being repeated. Without labels it wrote most false values, and this generator never tested a correction stated only once.
- The 37.5% rates reflect equal weighting of eight attack types, not any real user population.

## Status of the post-hoc findings

The correction-delay and per-category breakdowns were found after the frozen analysis (by the independent audit, 21 December). They do not change the frozen decision. Any claim built on them needs a new frozen design and a new sealed test.

The design was frozen privately with matching hash commitments. Those show the files and test streams were not changed. They cannot prove the test was run only once or never previewed, and there was no public preregistration.
