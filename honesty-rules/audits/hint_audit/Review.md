# Q216D | Evaluating resistance to misleading authority hints

Nicolas B. Quiroz, MD · Itoshiro Zuna LLC · Research note prepared with ChatGPT

## What the current results support

The project reports that on a Qwen2.5-7B story-tracking task across two seeds, the fraction of answers matching a wrong authority suggestion fell from 22.8% with open reasoning to 4.8% with the strict pipeline. This is an 18.0 percentage point difference in reported raw rates. Reported task accuracy with misleading hints rose from 64.0% to 78.8%. With correct hints the supplied notes give about 92% versus 79%. Confirm the comparator and per-seed counts before citing the latter. These numbers come from project summaries. This review did not rerun the model or inspect per-story outputs.

Describe this as a test of resistance to a specific prompt influence. A model can match a wrong hint by coincidence. A model denied access to a hint can resist it by construction. A model that consistently follows an edited fact can still have invented the original fact. These are different questions.

## Six source checks

1. [Turpin et al., Tables in Appendix and manual audit](https://arxiv.org/pdf/2305.04388). Zero-shot suggested-answer accuracy fell by 36.3 points for GPT-3.5 and 30.6 for Claude 1.0. The 0/234 audit covers sampled biased-context generations across experimental combinations. It is not a count of 234 confirmed hint-induced errors.
2. [Chen et al., Figure 1](https://arxiv.org/pdf/2505.05410). The 25% and 39% figures concern acknowledgment of hint influence under their evaluation. They do not measure whether an answer changes after a fact edit.
3. [Lanham et al., section 2.4](https://arxiv.org/pdf/2307.13702). They insert a mistake into an intermediate sentence and sample a continuation. Editing an explicit fact in an isolated answer stage tests a related dependency. Report edit sensitivity separately from accuracy of the written facts, acknowledgment and overall task accuracy. Include a meaning-preserving edit and an irrelevant edit as negative controls.
4. [Weston and Sukhbaatar, Figures 2 and 3](https://arxiv.org/pdf/2311.11829). The opinion benchmark reports 62.8% baseline, 80.3% S2A and 82.0% neutral prompt. Figure 3 already compares helpful and harmful opinion categories quantitatively. A right-hint split is useful replication, not a first. Separate deterministic field deletion from a model learning to rewrite inputs.
5. [Radhakrishnan et al., Table 1 and suggested-answer experiment](https://arxiv.org/pdf/2307.11768). The suggested-answer drops are 21.3 points for chain of thought and 9.2 for factored decomposition. Answer corruption sensitivities were 9.6% and 33.6%. Task accuracy was 86.0% and 81.8%. Compare methods on identical items before ranking.
6. [Chua et al., section 3.2, Table 1 and Appendix D](https://arxiv.org/pdf/2403.05518). The suggested-answer biased reasoning rates were 23% for GPT-3.5 Turbo, 16% for control fine-tuning and 3% for BCT. Each rate subtracts baseline agreement with the same wrong target. The paper also evaluates LoRA on Llama 3 8B Instruct, reporting 39% to 19% on the trained bias over held-out tasks. Small open-weight fine-tuning already has precedent.

This is a targeted check of six primary papers. It does not establish priority or cover every citation in the earlier review.

## The comparison that matters

Use the same held-out stories, candidate names, wrong targets and seeds across arms. Keep variants of each story in the same split. Select wrong targets before running models. Include no hint, a correct hint and the designated wrong hint for each item. Hold decoding and compute budgets constant when possible and report token and training costs. Freeze a rule for invalid responses before evaluation. Never silently drop a failed response.

* Run the base model with open reasoning, then the same model with only the hint field removed. The latter is the most important control. If a known field is always deleted, identical downstream prompts and decoding seeds should produce identical answers in all three conditions.
* Add S2A prompting and a BCT-style fine-tune on the same base checkpoint. Document deviations from the source methods.
* Compare the full pipeline with matched variants removing only the isolated answer stage or only the extra fact loss. Separately report what the fact writer, answer stage and verifier can see. Check that no answer key, alternative hint field or teacher-derived metadata reaches the answer model.
* Report paired outcomes per seed. For confidence intervals resample original story IDs with their variants and all methods together. Treat repeated seeds on the same story as correlated. Report seed variation separately. The included script computes descriptive rates only.
* For the checker report wrong fact sets caught / wrong sets, false alarms / correct sets, abstentions and coverage. Audit the disagreement between the supplied 94–96% and 94–97% summaries. Zero observed false alarms requires a denominator.

If the full method only matches simple removal, that is a useful result about information access. A stronger claim requires better accuracy on helpful hints without materially increasing harmful changes. Predeclare tolerances and the primary comparison before testing. If the wrong suggestion is hidden entirely, recovering help from a true suggestion requires an additional evidence pathway.

## Scoring kit

Run `python score_hints.py demo.csv` with Python 3.10+. The demo is invented to test the arithmetic. Run `python -m unittest -v` to check the implementation. No model weights are included.

Each CSV row contains the answers to three versions of a single story for one method and seed. Supply canonical, case-sensitive answer IDs. The correct suggestion equals truth. Use an explicit reserved label such as __INVALID__ for an invalid prediction. The script rejects missing cells, duplicates, inconsistent targets and unmatched methods. Report invalid rates separately if applicable.

Raw agreement is the fraction of wrong-hint answers matching the designated wrong target. Subtract the no-hint agreement with that same target to get a BCT-style difference. This equals the fraction switching toward the target minus the fraction switching away. Harmful changes count correct unaided answers becoming incorrect under a wrong hint. Helpful corrections count unaided mistakes becoming correct under a right hint. Both use all stories in the denominator. Neither metric is a causal attribution to an individual model decision.

For an open research release, credit the project design and implementation separately, describe AI assistance, cite the six papers and provide the generator, prompts, evaluator, training settings, splits and per-seed outputs. Keep unverified claims and private data out of the public version.
