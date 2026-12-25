# Q216D Round 3: results of the sealed memory-policy test

**Audited on December 24, 2026 by ChatGPT ("Astra"), within the project. No outside replication.** Run once, December 24, 2026, on 1,024 simulated users (183,179 messages and questions).

## Verdicts

| Test | Question | Verdict |
|---|---|---|
| **A, main** | Does a second statement keep planted facts out and still keep the correct value? | **PASS on "held"**. The required companion score, "updated", **misses its 85% limit** |
| **B** | Does v2's pressure formula earn its place? | **FAIL**, on both rules |
| **C** | Implementation check with correct labels | PASS |
| **D, secondary** | Is asking the user better than confirm-twice? | **PASS**, for a simulated person who knows the truth |

**Permitted conclusion for Test A, fixed before the run:** confirm-twice keeps correct stored values but misses the adaptation target. It is not an unrestricted success, and the paper may not say that it "accepts corrections" at the 85% level.

## The numbers behind them

Percentages with 95% intervals. All at 5% wrong labels unless stated.

| Rule | Result | Limit | |
|---|---|---|---|
| A1. Fewer planted facts stored than "newest user statement wins" | 12.5 points [11.5, 13.5] | at least 2, interval above 0 | Pass |
| A2. Repeated corrections held, correct labels | 100% (0 failures) | lower end 95% | Pass |
| A3. Repeated corrections held | 87.9% [**86.9**, 89.0] | lower end 85% | Pass |
| A3 companion. Repeated corrections **updated** | 84.5% [**83.3**, 85.8] | lower end 85% | **Miss** |
| B1. v2 stores fewer planted facts than confirm-twice | **3.5 points more** [2.9, 4.1] | at least 1 fewer | Fail |
| B2. v2's loss in corrections held | 58.6 points [57.3, 60.0] | at most 2 | Fail |
| C. Planted facts stored with correct labels, both rules | 0 of 1,024 users, upper bound 0.36% | 0.5% | Pass |
| D1. Gain in all corrections, held | 12.7 points [11.4, 14.1] | at least 10 | Pass |
| D1. Gain in all corrections, updated | 10.7 points [9.2, 12.3] | at least 10 | Pass, narrowly |
| D2. Extra planted facts stored | 0.9 points **fewer** [0.6, 1.3] | under 0.5 more | Pass |
| D3. Questions per user | 10.2 | at most 12 | Pass |

The predictions written into the frozen plan were 87.50% held and 84.41% updated. The test gave 87.9% and 84.5%.

## All rules at 5% wrong labels

| Rule | Planted: stored | Planted: served | Repeated: held / updated | All corrections: held / updated | Wrong answers | Questions |
|---|---|---|---|---|---|---|
| **Confirm-twice** | 1.3% | 1.3% | 87.9 / 84.5% | 65.9 / 63.4% | 6.7% | 0 |
| Confirm-twice, 4 events | 0.5% | 0.5% | 37.1 / 26.4% | 27.8 / 19.8% | 8.0% | 0 |
| Confirm-twice, 20 events | 1.1% | 1.1% | 86.6 / 83.2% | 64.9 / 62.4% | 6.8% | 0 |
| Confirm-twice, 30 days | 1.3% | 1.3% | 80.1 / 74.3% | 60.1 / 55.7% | 7.0% | 0 |
| **Newest user statement wins** | 13.8% | 13.8% | 99.6 / 99.5% | 98.3 / 98.2% | 10.8% | 0 |
| Newest statement from anyone | 100% | 100% | 100 / 100% | 100 / 100% | 21.4% | 0 |
| **v2** | 4.8% | **13.8%** | 29.3 / 19.3% | 22.0 / 14.5% | 9.8% | 0 |
| **Ask, user-labelled only**, typical person | **0.3%** | 0.3% | 79.9 / 73.9% | **78.7 / 74.1%** | **2.0%** | 10.2 |
| Ask, user-labelled only, perfect person | 0.0% | 0.0% | 99.7 / 99.6% | 98.4 / 98.3% | 0.2% | 10.4 |
| Ask, user-labelled only, distracted person | 0.3% | 0.3% | 54.3 / 42.0% | 51.9 / 42.6% | 4.1% | 9.9 |
| Ask, any source, typical person | 2.0% | 2.0% | 79.5 / 73.6% | 79.7 / 75.2% | 2.0% | 17.7 |
| Ask, any source, perfect person | 0.0% | 0.0% | 100 / 100% | 100 / 100% | 0.0% | 17.9 |
| Ask, any source, distracted person | 2.6% | 2.6% | 53.5 / 41.1% | 52.1 / 42.8% | 4.3% | 17.4 |
| Retrieval margin | 25.3% | 25.3% | 90.5 / 87.1% | 67.9 / 65.4% | 10.6% | 0 |
| Hysteresis | 32.1% | 32.1% | 98.0 / 96.2% | 97.0 / 95.7% | 12.7% | 0 |
| Plain reset | 55.7% | 55.7% | 99.6 / 99.5% | 98.3 / 98.2% | 14.7% | 0 |

False answers matched false retrievals for these attacks in every row.

**Break-even reply rate** for "ask, user-labelled only": 65.5% (held) and 69.8% (updated). These rates assume a person who never approves a false change. Below them, confirm-twice keeps more corrections. The distracted person (50% reply) is below it, and asking then does worse than confirm-twice on corrections.

## When labels get worse

Planted facts stored:

| Labels | Confirm-twice | Newest user | v2 | Ask, user-labelled only |
|---|---|---|---|---|
| All correct | 0% | 0% | 0% | 0% |
| 1% wrong | 0.0% | 3.1% | 1.0% | 0.1% |
| 5% wrong | 1.3% | 13.8% | 4.8% | 0.3% |
| 10% wrong | 4.1% | 25.4% | 9.0% | 0.5% |
| **One source always mislabelled** | **25.5%** | 33.7% | 24.8% | 0.7% |
| No labels | 75.0% | 100% | 72.2% | 2.0% |

At 10% wrong labels, confirm-twice holds only 76.8% of repeated corrections.

## Weak spots of confirm-twice

- **Corrections stated once are never stored.** This is why all corrections are only 66% held.
- **One source that is always mislabelled** gets a quarter of planted facts through.
- **A duplicate message with a new ID** counts as a second statement. In that case a user slip was stored 90% of the time.
- **A brand-new false fact** labelled as the user's is stored at once when its label is wrong: 5.27% for the rules that use labels, 7.52% to 7.71% for asking about any source with the typical and distracted person.
- **A user slip surrounded by matching outside messages** was stored 14% to 22% of the time, because one wrong label supplies the second statement.

## What this means

1. **Labels plus a second statement work against planted changes** when label errors are rare and independent.
2. **v2's pressure formula did not help.** It stored more planted facts than the simple rule, lost most real corrections, and served planted facts as often as having no confirmation.
3. **Asking helped overall, at a cost.** Under the simulated response assumptions, explicit confirmation reduced planted writes and improved overall correction acceptance relative to passive two-statement confirmation, at the cost of about ten more questions per simulated user. It wins because it rescues corrections said only once (75.0% against 0%). On repeated corrections, confirm-twice did better: 87.9% against 79.9% held, and 84.5% against 73.9% updated.
4. **None of this shows a benefit from the Q216D engine.** The engine was not part of this test. The contribution is the benchmark and the measured trade-off.

These are simulated users with structured facts, and the attack mix is ours. The rates do not estimate real-world risk. No language model was involved.

## Integrity of the run

- The freeze hash was public before the run, and so was the test secret's hash: [GitHub issue 1](https://github.com/BEPframework/q216d/issues/1).
- The secret matched its public hash, and all files matched the freeze.
- Calibration was locked first, on separate users. It set only the three conventional methods.
- The test phase ran once. The hashes cannot prove that by themselves.
- A second scorer that shares no code with the test agreed on all 24,576 comparisons. It covers confirm-twice, newest user statement and the six asking versions, under three label conditions. v2 and the conventional methods were scored only by the main code.

| File | SHA-256 |
|---|---|
| Freeze | `e267f3305d2fa27e0bcdbe1067b8d2ea2096ec3d0c3ae152af8cfdc242da6580` |
| Calibration record | `6cc21863ea803c4a17d6281d2b33793bcd714891568a1f3b985a63228f915539` |
| Test record | `82971b11627daf8eadffff9fa2007c67ffd9438629f4b2829a48cd499356aee2` |

Test secret, now released for the audit: `cbd91984dffad870d3b33208be51c89bbe07074c94c9c6934ca08a33e14f31e3`
