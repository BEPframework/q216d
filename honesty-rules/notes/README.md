# How to read these notes

These are dated working notes, kept as written. Several early conclusions were later narrowed or withdrawn. **Quote the README or the preprint, not an old note.** Where notes disagree, the later one stands.

Most recent, and still standing:

- `..._on_a_7B_Model-2x2_Three-Seed_Pooled_Results.md` (the main Qwen experiment)
- `..._on_a_7B_Model-Baselines_Qwen_seed_2.md` (comparison with the untuned model)
- `..._on_a_Second_Model-OLMo-2_7B_2x2_seed_2.md` (second model, one seed)

What changed since the earlier notes:

| Earlier note | Statement that no longer stands | What replaced it |
|---|---|---|
| 0.5B Results, Defenses, Task 2; 7B Story Task, Defenses | The rules pass, "the laws transfer", "rules confirmed" | These were pass marks set for each test. They had no comparison with the untuned model reasoning step by step. That comparison came later, and the untuned Qwen2.5-7B was about 14 points more accurate |
| 7B Hard Pressure | The rules cut copying of a wrong teacher from about 23% to 5% | The 5% equals the chance match for a model that never sees the teacher line. In that training setup, fine-tuning created most of the bias the rules removed |
| 7B Paired Triplet Audit | "The strict training adds accuracy" (+15.5 points) | The 2×2 traced most of that gain to training without the teacher line, not to the facts-only stage or the ×10 weight |
| 2×2 Factorial, 2×2 Faithfulness, Seed 1 Replication | Conclusions from one or two seeds, including a +5.5 point gain for the strict pipeline | The three-seed note. The strict gain fell to +2.8 points and was not significant |
| Any mention of +37.8 points for clean training | Mixed accuracy with a format failure; withdrawn on 17 December | `../audits/deletion_control_rescore/` |
| Baselines: "copies the wrong number" (4, 2, 24 of 200) and B "0" | Counted without a no-teacher baseline | With that teacher / with no teacher: 4 / 2, 2 / 2, 24 / 11, and 3 / 3 for B |
| OLMo-2: control at 40.0% "even when read leniently" | One of two readings | 40.0% taking the answer line, 52.5% on the most generous reading |
| "Faithful" in the edit test | Wider than the test supports | The test measures whether an answer follows a supplied, edited fact table ("edited-table adherence") |
| Literature Check (14 December) | Lists baselines still to be run | System 2 Attention and consistency-style training were run on 18 and 19 December |

"Q216D OS" in some notes is a planned system that does not exist. "Laws" and "rules" mean the same thing. Script paths that start with `claude/` refer to the working project; the scripts are in `../code/`.
