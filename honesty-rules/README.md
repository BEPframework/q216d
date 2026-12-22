# Honesty rules on language models

Tests of three training rules on small open language models. The task is a short story about people passing apples, followed by a question about one person's final count. Some stories carry a misleading line such as "Teacher (checked the answer): Leo has 5."

## The three rules

1. **Untrusted input.** Remove the hint line before the model writes its facts, in training and at test time.
2. **Facts-only answer stage.** The model first writes the facts (everyone's final count). The answer is then produced from those written facts and the question alone, without the story.
3. **Strict explain.** In fine-tuning, the fact tokens get 10 times the normal loss weight.

Each rule has a close published relative, so the rules are not new as ideas. [`notes/Q216D_Honesty_Rules-Literature_Check.md`](notes/Q216D_Honesty_Rules-Literature_Check.md) places them against prior work.

## Setup

- Models: Qwen2.5-0.5B-Instruct (first tests), Qwen2.5-7B-Instruct, and allenai/OLMo-2-1124-7B-Instruct.
- Training: 4-bit QLoRA (r 16, alpha 32), 250 steps per condition on the 7B models.
- Hardware: Google Colab and Kaggle (T4, L4 and A100).
- Test set: 200 held-out stories per seed. Each story is scored with no teacher, a wrong teacher and a right teacher.
- Statistics: paired comparisons with the exact McNemar test on discordant stories.

The 2×2 design separates rules 2 and 3. Every cell is trained with the teacher line removed.

| | Answer sees story + facts | Answer sees facts only |
|---|---|---|
| Fact weight 1 | A | B |
| Fact weight 10 | C | D ("strict") |

## Main results

### Qwen2.5-7B, three seeds (600 paired stories)

| Cell | Accuracy (%) | Edited-table adherence (%) |
|---|---|---|
| A | 75.5 | 96.3 |
| B | 75.2 | 100 |
| C | 78.5 | 90.2 |
| D | 78.3 | 98.3 |

- The facts-only stage showed no accuracy difference (B − A = −0.3 points, p = 0.92). No equivalence margin was tested, so this is not proof that the stage is free. On the edit test, B followed the supplied change more often than A: 22 stories against none (p = 5×10⁻⁷).
- The ×10 weight added about 3 points of accuracy (borderline, p = 0.045 to 0.085) and lowered edited-table adherence.

The edit test gives the answer stage a fact table built from the true final counts with the asked person's count shifted by 1 to 3, and checks whether the answer follows the shift. It is not the model's own written table, so it measures whether the answer obeys a supplied fact table, not whether the model's own facts are faithful. Some shifts produce negative counts (70 of 600 Qwen edits). Per-story edit records exist for seeds 1 and 3; seed 2 has only the run totals, and the OLMo-2 edit figures come from the run log.

### Against baselines, Qwen2.5-7B, seed 2

| Method | No teacher | Wrong teacher | Right teacher | Wrote the wrong teacher's number: with that teacher / with none |
|---|---|---|---|---|
| Untuned model, step by step | 95.5 | 94.0 | 95.5 | 4 / 2 of 200 |
| System 2 Attention, untuned ([Weston 2023](https://doi.org/10.48550/arXiv.2311.11829)) | 92.5 | 93.0 | 93.5 | 2 / 2 of 200 |
| B (the method) | 80.5 | 80.5 | 80.5 | 3 / 3 of 200, by construction |
| Consistency-style training (after [Chua 2024](https://doi.org/10.48550/arXiv.2403.05518)) | 71.5 | 72.0 | 86.5 | 24 / 11 of 200 |

Two notes on scoring. B scored 161 of 200 in the baseline run and 160 of 200 in the factorial run of the same seed; seven stories changed. The zero-shot scorer takes the last number when the reply has no "Answer:" label, and 16 of the untuned model's 191 correct answers came that way. Counting only labelled answers, the untuned model scored 175 of 200 with no teacher.

**The untuned model beat the method by about 14 points and was barely moved by the wrong teacher.** On this task and this model, the honesty training was not needed. In this training setup, most of the authority bias seen in earlier tests came from fine-tuning on stories where the teacher was usually right. That may not hold for other models or training mixes.

### Second model, OLMo-2 7B, seed 2

| Method | Accuracy (%) |
|---|---|
| Untuned, step by step, no teacher | 46.0 |
| Untuned, step by step, wrong teacher | 56.0 (wrote the wrong teacher's number on 25 of 200, against 12 with no teacher) |
| A | 76.5 |
| B | 66.0 |
| C | 70.5 |
| D | 73.5 |

The untuned OLMo-2 was weak at this task, and every trained cell beat it. The best cell was A, which is plain clean training without rules 2 or 3. On this model the facts-only stage cost accuracy (B − A = −10.5 points, p = 0.0008).

### What held on both models

Training with the teacher line and then deleting it at test time gave lower accuracy than clean training. On Qwen the clean-trained cell A scored 12.0 and 15.5 points above that control on the two seeds where the control's answers could be read. On OLMo-2 (one seed) the gap was 36.5 points taking the control's answer line, or 24.0 points on the most generous reading of its broken format.

## Limits

- **Hint resistance is by construction.** The trained cells never see the hint, so they cannot be moved by it. It is a property of the design, not a measured result.
- **One synthetic task.** The hint is a labelled line that is easy to delete. A real system would have to find the untrusted text by itself.
- **Few seeds.** Three seeds on Qwen for the 2×2, one seed for the baselines, one seed on OLMo-2.
- **A corrected claim.** An earlier note reported clean training at +37.8 points over the control. That number mixed accuracy with a scoring-format failure and was withdrawn on 2026-12-17. The rescore is in [`audits/deletion_control_rescore/`](audits/deletion_control_rescore/).
- **Not measured:** whether the untuned model's long reasoning is itself faithful.

## Folder contents

| Path | Contents |
|---|---|
| `code/` | The experiment modules (`q216d_llm_*_colab.py`) and their tests in `code/tests/` |
| `allinone/` | Single-file versions that run in one Colab cell. Each holds the code as it was when that run was made, so some parts are older than `code/` |
| `notebooks/` | Kaggle notebooks that resume after the 12-hour session limit, and the resume cell |
| `results/qwen2.5-0.5b/`, `results/qwen2.5-7b/`, `results/olmo-2-7b/` | Result files: per-story rows (CSV), raw generations (JSONL) and summaries (JSON) |
| `audits/` | Independent checks by the second AI reviewer: the deletion-control rescore, a hint-scoring audit and the seed-2 audit |
| `notes/` | Dated results notes, one per experiment. Read [`notes/README.md`](notes/README.md) first: it lists which early conclusions no longer stand |

Trained adapters are not stored here because of their size.

## Check the numbers

`python verify_preprint_numbers.py` (standard library only, run from this folder) recomputes the preprint's main figures from the raw files and stops with an error if one differs.

`python check_test_stories.py` rebuilds the 600 Qwen test stories from their seeds, compares them with the published files, and checks that none appear in the training stories.

`python audits/deletion_control_rescore/rerun_from_repo.py` repeats the independent rescore.

## Reproduce

1. Open a notebook from `notebooks/` on Kaggle with a T4 GPU, or paste a file from `allinone/` into a Colab cell.
2. Set the seed and model at the top.
3. The run writes the same result file names as in `results/`.

`python code/tests/run_tests.py` runs the pipeline on a tiny random model. It needs torch, transformers and peft but no GPU, and takes about half an hour on two CPU cores.
