# Learner pilots

Tests of an evidence-gated record on student data. A "skill certificate" says a student has mastered a skill. A plain estimator grants and revokes certificates as its estimate crosses a threshold, so one bad session can revoke a skill the student really has. The Q216D "hybrid" rule commits a change only after pressure has built up over time, and treats a student's own confidence rating as an untrusted channel that can add pressure but can never commit a record by itself.

## Data

Two public education datasets, read from their original sources and **not stored here** (see [`../DATA.md`](../DATA.md)):

- Riiid (EdNet-derived) answers: rounds R1 and R2, 1,997 training and 1,997 test students.
- Eedi (NeurIPS 2020 Education Challenge) maths answers with confidence ratings: R3 (1,080 + 1,080 students) and R4 (1,077 + 1,078 fresh students, R3 pool excluded).

Earlier synthetic rounds (v1 to v4) are in `results/synthetic_*`.

## Results

"Mastered" means at least 3 of the student's next 4 answers on that skill were correct. All methods were tuned on training students to one shared coverage target, and predictions were written before each run.

**R4, Eedi, fresh students** (hybrid + confidence against hysteresis that treats confidence as weak evidence):

| Measure | Hybrid + confidence | Comparison method | Verdict |
|---|---|---|---|
| Revoked a later-proven skill after a bad session | 0.23% | 5.52% | ratio 0.04, prediction held |
| False mastery (certified, then failed later) | 17.7% | 15.5% | 2.2 points worse (95% CI 1.1 to 3.2), prediction failed |
| Certificate flips per student | 23.6 | 25.8 | ratio 0.91, prediction of "at most half" failed |
| Overconfident states certified | 39.8% | 36.2% | 3.6 points worse, prediction failed |
| Coverage of later-confirmed skills | 16.0% | 15.8% | matched |

**Earlier rounds**

- R1 (Riiid, BKT estimator): hybrid cut flips from 32.8 to 11.9 per student and bad-session revocations from 6.4% to 1.1%, at 1.3 points more false mastery.
- R2 (Riiid, stronger Elo estimator): simple two-threshold hysteresis did as well as the hybrid rule on bad-session revocations (2.0% against 2.2%) with lower false mastery. On a strong estimator, hysteresis is the baseline to beat.
- R3 (Eedi): a credulous use of confidence certified overconfident states 3.3 times as often as ignoring it. The hybrid rule had zero bad-session revocations but lower coverage, which is why R4 was run at matched coverage.

## Conclusion

The gated record does one thing well: it almost never revokes a real skill after one bad session. It pays for that with about 2 points more false certification, and it does not reduce overconfident certification. An energy or response-time term added nothing measurable.

## Limits

- "Mastered", "bad session" and "overconfident" are proxies defined from the answer logs.
- Two datasets, one subject area each.
- Intervals are bootstrap intervals over test students.

## Folder contents

- `code/`: one script per round (Kaggle notebooks in script form).
- `results/`: per round, `predictions.txt` and `results.json`. These hold aggregate numbers only, with no student rows.
