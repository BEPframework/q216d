# Q216D deletion control | 17 December 2026

Nicolas B. Quiroz, MD · Analysis prepared with ChatGPT (Oren)

## Replacement for the research summary

The original parser penalized responses that did not contain an explicit Answer label. In seed 3, accepting an initial A label when that label was missing recovered 53 correct answers among 78 rejected outputs. Cell A, trained without the teacher line, scored 75.5% versus 60.0% for the deletion control. Seed 2 scored 81.5% versus 69.5%. Seed 1 lacks raw generations for rescoring. The original pooled difference of 37.8 percentage points combines answer accuracy and formatting compliance. We withdraw it as an estimate of the gain in answer accuracy.

## Replacement for the three-seed results

| Seed | Cell A | Control original | Unparsed | Control with fallback | A minus fallback |
|---|---:|---:|---:|---:|---:|
| 1 | 139/200 | 20/200 | 174 | Unknown | Unknown |
| 2 | 163/200 | 139/200 | 0 | 139/200 | +12.0 points |
| 3 | 151/200 | 67/200 | 78 | 120/200 | +15.5 points |

This is a post hoc sensitivity analysis. Keep the original parser results as a format-sensitive endpoint. For the secondary score use the original Answer label first, then a leading A label, then the phrase “the answer is” with a number. All seed-3 outputs had a leading A. In s96, s118 and s143 the leading and explicit answers differed. Reading the leading answer first yields 118/200 (59%) and a 16.5-point gap. Seed 2 had no conflicts. Two-sided exact McNemar tests on discordant story pairs yielded 39 vs 15 (p = 0.001496) for seed 2 and 41 vs 10 (p = 0.00001474) for seed 3 with the fallback rule. The tests assume independent stories within each seed. They do not measure variation across training runs.

Seed 1 scored 20/26 among parseable answers. Those answers are a selected subset. Holding all parsed answers fixed, the 174 rejected cases could add 0 to 174 correct responses. The fallback control total across seeds is therefore between 279 and 453 of 600, against 453 for A. The pooled accuracy advantage lies between 0 and 29 points. These are logical bounds, not confidence limits. No point estimate is warranted.

Cell A and strict_rules are different methods. This comparison uses the factorial export. The earlier triplet study used a different export. Do not substitute its counts. The factorial code reuses one prediction across all three hint columns when the hint is removed. The triplet script likewise computes the strict result once. Invariance follows from that design. These repeated columns provide no independent evidence of learning to reject advice. Training with the cue is one explanation for the format shift. The outputs alone do not establish its cause.

## Reproduction

Run python rescore.py PATH_TO_uploads_from_nico with Python 3.10+. The script uses the three numbered CSVs and available generation logs. It ignores the local pipeline smoke test. Add q216d_factorial_generations_seeds_1.jsonl to a working copy of the input folder and rerun for seed 1. It checks against the saved CSV before accepting any recovered answers. Repeated CSV exports and repeated hint columns do not count as additional stories. labels.csv contains only extracted labels, with blanks for absent formats. No model was retrained or rerun.
