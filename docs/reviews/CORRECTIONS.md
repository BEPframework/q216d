# Corrections applied on 21 December 2026

*This is the full list for the whole Q216D project. Some rows concern studies that are not in this release (the memory gauntlet, learner pilots and Mirror Mind); their files will come with those studies. The review's working files that mostly concern those studies (`02_*`, `03_ledger*`, `03_support*`, `03_extra*`) are held back for the same reason, so `SHA256SUMS.txt` lists some files that are not here.*

An independent review (ChatGPT, "Astra"; full report in `astra_2026-12-21/03_Review.md`) checked the 20 December draft against its result files. Claude rechecked each item below against the files before changing the text.

| Was | Now | Evidence |
|---|---|---|
| The facts-only stage made answers "follow the model's own written facts" on 600 of 600 stories | The edit test supplies a fact table built from the true counts with one value shifted; it measures obedience to a supplied table, not faithful generation of one. 70 of 600 Qwen edits had a negative count. Seed 2 has totals only, no per-story records. | `honesty-rules/code/q216d_llm_faith2x2_colab.py` lines 47–56; `q216d_llm_hard_colab.py` lines 73–77 |
| Stories had five to seven moves | Four to seven completed moves (76 of 600 had four) | `q216d_llm_hard_colab.py` lines 53–65 |
| The facts-only stage "did not change accuracy" | No difference was found; no equivalence margin was tested | 48 against 50 discordant stories, p = 0.92 |
| Seed 2 B reported without noting two runs | B scored 161/200 in the baseline run and 160/200 in the factorial run; seven stories differ | the two `rows` CSV files for seed 2 |
| Untuned Qwen 191/200 with no note on scoring | 16 of those came from the last-number fallback; 175/200 counting labelled answers only | `q216d_llm_baselines_colab.py` lines 41, 66–70 |
| "About 40% cut off" at 320 tokens | About 40% ended without an answer label; truncation was not confirmed | no stop reasons were saved |
| OLMo-2 gained 20 to 30 points | 10 to 30 points, depending on the comparison | 46% (no teacher) and 56% (wrong teacher) untuned baselines |
| Gauntlet: the channel rule "stopped every attack"; retrieval with the rule served no planted value in any category | The rule kept all planted values out of final memory (0 of 60 per seed), but planted values were still served in a few answers (v2 mirror 2/12 on seed 0; filtered retrieval 1/12 reworded on seed 1). The filtered arm shares the rule's bookkeeping, so it is not an independent control | `memory-gauntlet/results/gauntlet_results.json` lines 28, 242 |
| Gauntlet: 36 was not reconciled | 36 of 60 per seed confirmed by an independent replay of the bookkeeping | `astra_2026-12-21/02_Gauntlet.md` |
| Learner pilot "on more than 8,000 real students" | The headline comparison used 1,078 held-out students (Eedi R4) | `learner-pilots/results/real_r4_eedi/results.json` |
| Mirror Mind v6: canonical forwarding "raised routing to 1.0" | Routing was already 1.0; forwarding raised paraphrase recall from 0.37 to 0.57 | `mirror-mind/results/v6_qwen3-4b/results.json` |
| Mirror Mind v3: the model "said yes" 0.934 and 0.917 of the time | Those are AUROC values, not yes rates | `mirror-mind/results/v3/results.json` |
| Mirror honesty v11: shuffled pairing gave "the same results" | Similar results (0.921 against 0.917). The raw outputs were not kept; a rerun on 21 December gave 0.920 against 0.915, with the same seeds passing | the v11 dated note; `mirror-honesty-env/results/honesty_v11_rerun_2026-12-21/` |
| Recurrent mirror gate cut faults from 50% to 1.4% | Plain smoothing alone reached 6.6%, and every smoothed version, gated or not, cost genuine updates (about 17.5% against 0%) | `neuralese-mirror/results/q216d_mirror_attractor_results.json` |
| Honesty rules: models "copied" the wrong teacher's number on 4, 2, 24 (Qwen) and 25 (OLMo-2) of 200 stories, with no baseline | The same models wrote that number with no teacher on 2, 2, 11 and 12 stories. Both counts are now shown | the baselines `rows` CSV files; `honesty-rules/verify_preprint_numbers.py` |
| OLMo-2 cue-trained control 40.0% "even when read leniently", 36.5 points below A | 40.0% takes the answer line and leaves 24 unreadable; the most generous reading gives 52.5%, 24.0 points below A | OLMo-2 factorial generations file; the same script |
| Preprint: "faithful" as the label for the edit test; "most of the authority bias was put there by the training data"; "we release the per-story outputs" | "Edited-table adherence"; limited to the tested model, task and training setup; "available per-story outputs" | second review by Astra, 21 December, which also reran `verify_preprint_numbers.py` with no differences |
| Lean build not rerun | Rebuilt with Lean 4.24.0; all seven modules pass | `formal/q216d_mirror/lake_build_2026-12-21.txt` |

The seven Mirror Mind result files with bare `NaN` values were rewritten on 21 December with `null` in those places and no other change.

Still open from the review: the controller's 0.999 ratio cannot be recomputed from the saved files; cryptographic strength is unverified.

## 22 December 2026: review of the Round 2 technical report

An independent AI review (ChatGPT, "Astra"; `astra_2026-12-22/`) corrected draft 1. These points also apply to earlier notes in this repository:

| Earlier statement | Correction |
|---|---|
| The Q216D layout, or the mirror, detects faults better than controls | The advantage is from grouping residuals along the boundaries where faults were planted. With the invert-and-mirror step removed, all 240 rates are identical (`neuralese-mirror/results/monitor_controls_2026-12-22/`) |
| Localization 99.9% and 94.2% | Those used a fresh noise draw. On the same draw as the alarm, 99.99% and 99.88% of alarms name the right density. No other method was scored for location |
| The two-layer mirror test fails "whatever seeds 3-5 show" | Printed values are rounded, and one comparison is a rounded tie, so this cannot be established for every rule. The primary mirror scores missed both times. The run is incomplete |
| The engine is identical on every machine | Shown for v1 and v2 on a cloud workspace and Kaggle, and for v2 and v3 on two x86-64 computers (`engine-kai-integrity/results/engine_fingerprints_2026-12-22.txt`) |
| Pole switching has probability 0.07 | It is 0.07 x (0.22 - s)/0.22 below the threshold |
| Densities never influence each other | No density reads another's state, but the shared random stream passes disturbances on indirectly |
| The connected controller "tied" with a simple filter | Median RMSE ratio 0.999249; better tracking in 23 of 40 settings; no worse on both measures in 15 of 40. Raw tracking data are not archived |
| Monitors compared "at equal false-alarm rates" | They shared a calibration target. Observed false alarms were 5 to 7 of 128 |
