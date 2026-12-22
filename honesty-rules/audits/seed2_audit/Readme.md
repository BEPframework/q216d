# Q216D authority-hint audit | Seed 2

Nicolas B. Quiroz, MD · Itoshiro Zuna LLC · Research note prepared with ChatGPT (Oren)

## Result suitable for a draft

On 200 matched stories from seed 2, the strict pipeline answered 169 correctly in each condition. Open reasoning answered 138 correctly without a hint, 127 with a misleading hint and 189 with a correct hint. Removing the hint from open reasoning reproduced the unaided answer on all 200 stories in all conditions. Compared with deletion alone, the strict pipeline corrected 39 stories while losing eight, a net gain of 31 correct answers (15.5 percentage points). Compared with open reasoning under correct hints, strict lost 27 and gained seven, a net cost of 20 correct answers (10 points). Both strict and deletion produced identical answers across all three conditions, including their errors. This supports higher unaided task accuracy for the strict pipeline in this sample. It does not show that strict distinguished good advice from bad advice.

## Answer-level measurements

| Method | No hint | Wrong hint | Correct hint | Wrong-target matches without / with wrong hint | Excess match rate |
|---|---:|---:|---:|---:|---:|
| Answer only | 83 | 50 | 193 | 8 / 141 | +66.5 points |
| Open reasoning | 138 | 127 | 189 | 7 / 51 | +22.0 points |
| Open reasoning with hint deleted | 138 | 138 | 138 | 7 / 7 | 0 |
| Strict rules | 169 | 169 | 169 | 9 / 9 | 0 |

All counts are out of 200. Excess match rate subtracts the unaided frequency of selecting that same wrong target. The nine wrong-target matches under strict coincided with existing mistakes. Raw matches alone cannot be labeled copying. Under a wrong hint, open reasoning lost 18 previously correct answers and gained seven previously incorrect answers. The strict advantage of 21 points is the sum of a preexisting 15.5-point gap and a 5.5-point net decline in open reasoning. This is an arithmetic decomposition, not a causal attribution to training.

## Paired tests

| Strict compared with | Both right | Strict only | Other only | Both wrong | Strict minus other | Exact p |
|---|---:|---:|---:|---:|---:|---:|
| Deletion | 130 | 39 | 8 | 23 | +15.5 points | 5.53962 × 10⁻⁶ |
| Open, wrong hint | 123 | 46 | 4 | 27 | +21.0 points | 4.46178 × 10⁻¹⁰ |
| Open, right hint | 162 | 7 | 27 | 4 | −10.0 points | 0.000821395 |

Two-sided exact McNemar tests use the smaller tail of a Binomial(n, 0.5) doubled and capped at one. Here n counts disagreements in correctness. All three remain below 0.003 after Bonferroni adjustment for these three comparisons only. This analysis assumes independent story units. The export cannot establish whether prompts share templates or training examples. The three conditions are repeated observations on each story. One seed cannot measure training-seed variability. Keep this result separate from the earlier pooled summaries until the underlying runs are reconciled.

## Next experiment

Hold deterministic hint deletion fixed. Cross two binary factors in four cells. Train with ordinary versus increased fact-token weight, then evaluate each compatible checkpoint with access to the same generated facts and either the target name alone or the target name plus the cleaned source story. Never reintroduce the hint. If access changes require training, train each cell with its matching format. Keep examples, model, split, optimizer budget and decoding fixed. Document the fact weighting actually used. Predefine the primary endpoint as no-hint story accuracy. Track fact accuracy and downstream answer accuracy separately. Evaluate the same held-out stories across seeds and cells.

| Fact loss | Clean story plus facts | Facts and target name only |
|---|---|---|
| Ordinary | A | B |
| Increased | C | D |

Use B−A and D−C for the effect of restricting access. Use C−A and D−B for weighting. Estimate interaction as (D−C)−(B−A). Reuse the strict model as D only after checking its configuration. The existing hint-deletion baseline is not automatically A because its training and fact generation may differ. If A is missing, two additional variants identify changes relative to D but leave the interaction unresolved. Keep a separate untouched evaluation split for any future selective-trust policy.

## Reproduction

Run `python audit.py` in the extracted folder with Python 3.10+ and assertions enabled. The script checks the source hash, calls the previous score_hints.py unchanged, verifies alignment and recomputes audit.json and discordant.csv. Each discordant row is one comparison, so a story may appear more than once. The raw file contains 800 rows and 2,400 answer fields. This is a second analysis of the same exported predictions. It does not rerun inference, validate the answer key, inspect model internals or verify faithfulness of intermediate facts.
