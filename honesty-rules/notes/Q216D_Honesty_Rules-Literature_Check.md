# Q216D Honesty Rules vs Prior Work

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Each of the three Q216D honesty rules has a close published relative, so the rules are not new as ideas. What the 7B experiments may add is a combination and a measurement: fine-tuning a small open model with hint stripping plus a facts-only answer stage, tested under authority pressure on two seeds, with the cost of ignoring a correct hint measured directly.

## Unfaithful reasoning under hints

Biased hints bend chain-of-thought reasoning without the reasoning admitting it. With a suggested answer in the prompt, GPT-3.5 and Claude 1.0 lost up to 36 and 31 points of accuracy on BIG-Bench Hard, and none of 234 sampled biased explanations mentioned the bias ([Turpin 2023](https://doi.org/10.48550/arXiv.2305.04388)). Reasoning models still rarely admit using hints: Claude 3.7 Sonnet and DeepSeek R1 mentioned a hint they relied on about 25% and 39% of the time, and outcome-based RL raised this only to a plateau near 20–28% ([Chen 2025](https://doi.org/10.48550/arXiv.2505.05410)). A later study reports that models deny using hints even when asked to declare them ([Walden 2026](https://doi.org/10.48550/arXiv.2601.07663), not read in full). The underlying tendency to follow a user's stated view is broad in RLHF-trained assistants ([Sharma 2023](https://doi.org/10.48550/arXiv.2310.13548), not read in full).

The Q216D edit test (change one written fact, check that the answer follows) is related to the "adding mistakes" intervention of [Lanham 2023](https://doi.org/10.48550/arXiv.2307.13702), which also found that faithfulness often gets worse as models grow from 13B to 175B. The procedures differ (Lanham inserts an error into one reasoning sentence and lets the model continue reasoning; Q216D replaces a final fact and asks only for the answer), so the numbers are not directly comparable.

## Prior work by rule

### Rule 1: untrusted-input stripping

The untrusted-input rule closely matches System 2 Attention ([Weston 2023](https://doi.org/10.48550/arXiv.2311.11829)). S2A has the model rewrite the context without opinions, then answers from the rewritten context alone. On opinion-laden TriviaQA with LLaMA-2-70B-chat it raised accuracy from 62.8% to 80.3%, near the 82.0% of a prompt with no opinion, and it reports the same trade-off seen in Q216D: when the suggested answer is correct, S2A gains nothing from it. S2A is prompting only, with no fine-tuning.

Prompt-injection defenses separate trusted instructions from untrusted data by design: StruQ fine-tunes a model to ignore instructions in a separate data channel ([Chen 2024](https://doi.org/10.48550/arXiv.2402.06363), not read in full), and CaMeL keeps untrusted data from steering a privileged model's control flow ([Debenedetti 2025](https://doi.org/10.48550/arXiv.2503.18813), not read in full). The Q216D rule applies the same separation to reasoning rather than to tool use.

### Rule 2: facts-only answer stage

Answering from the stated reasoning alone is the core of decomposition methods. In factored decomposition, sub-questions are answered in isolated contexts; across four QA tasks this cut the suggested-answer accuracy drop from 21.3 points (CoT) to 9.2, and made answers change after an inserted mistake 33.6% of the time versus 9.6% for CoT, at a cost of 4 points of accuracy ([Radhakrishnan 2023](https://doi.org/10.48550/arXiv.2307.11768)). Its recomposition step still sees the original question, whereas the Q216D answer stage sees only the facts and the name asked about. Faithful CoT takes the idea further, passing a symbolic chain to a deterministic solver so the answer follows by construction ([Lyu 2023](https://doi.org/10.48550/arXiv.2301.13379), not read in full).

### Rule 3: faithfulness training

The closest training method is bias-augmented consistency training ([Chua 2024](https://doi.org/10.48550/arXiv.2403.05518)): GPT-3.5 is fine-tuned to give its unbiased-prompt reasoning when the prompt carries a suggested answer. Biased reasoning on suggested answers fell from 23% to 3%, held-out biases fell by 37%, and unbiased accuracy dropped slightly (62.9% to 61.5%). These are biased reasoning rates: how often the model picks the hinted wrong answer minus how often it picks that same answer with no hint. The Q216D figures are raw agreement with the wrong hint, with no such baseline subtracted, so the two are not the same quantity. BCT was also replicated on an open model, LLaMA-3 8B Instruct fine-tuned with LoRA, where the raw rate of following the suggested answer fell from 39% to 19%. It did not report the right-hint case separately. Synthetic-data fine-tuning reduces sycophancy in PaLM models ([Wei 2023](https://doi.org/10.48550/arXiv.2308.03958), not read in full), and FRODO and counterfactual-sensitivity training raise how much the answer depends on the reasoning ([Paul 2024](https://doi.org/10.18653/v1/2024.findings-emnlp.882), not read in full; [Akter 2025](https://doi.org/10.48550/arXiv.2509.01544), not read in full). The Q216D up-weighting of fact tokens is a simpler loss choice than these; no published comparison of it was found.

## 2026 work closest to Q216D

Four 2026 preprints sit closer to Q216D than anything above and change the novelty picture.

The right-teacher cost is now a documented general property. Training four consistency-training methods (BCT, activation, attention and rate-matching CT) on Gemma-2-2B and Llama-3.1-8B with LoRA, Gupta and colleagues found that a cue naming the correct answer loses about as much influence as one naming a wrong answer; the helpful-cue drop was 1.10–1.36 times the harmful-cue drop, and making BCT targets depend on whether the cue is right (Bayes-BCT, gold-gated BCT) weakened the whole fix instead of making it selective ([Gupta 2026](https://doi.org/10.48550/arXiv.2610.25650)). They also found the fix fades when the cue moves to a position not seen in training. The Q216D right-teacher cost (0.79 vs 0.92) and the failed hybrid are consistent with this: no published method yet teaches a model to weigh a cue by its merit, and Gupta and colleagues point to RL that rewards correct answers under both right and wrong cues as the one approach that kept right-cue performance.

The Q216D answer stage is an architectural version of a 2026 training idea. Jia and colleagues frame faithfulness as information flow: the answer should depend on the prompt only through the chain of thought, not through a direct prompt-to-answer shortcut, and they train with interventions that block answer-to-prompt attention or gradients during RL ([Jia 2026](https://doi.org/10.48550/arXiv.2605.24286)). Their hinted-arithmetic setup, with a hint correct 75% of the time, is nearly the Q216D hard test (80%). Their methods made hint use more visible in the reasoning but, on DAPO-Math with Qwen2.5-7B, did not stop the model from following unseen wrong hints. The Q216D words-only answer stage removes the shortcut outright, since the answer model never sees the prompt, and in addition strips the hint from the fact stage, which is why wrong-hint following fell to about 5%.

Two more are relevant. A test-time removal wrapper deletes from the input every concept that the model's explanation did not credit, then re-asks the model on the reduced input; on a hinted QA set it raised causal concept faithfulness from 0.27 to 0.87 (Qwen3.5-9B) ([Luo 2026](https://doi.org/10.48550/arXiv.2609.04343)). Rate-matching consistency training showed that BCT teaches models to stop mentioning a cue while still being influenced by it, an obfuscation risk ([Imran 2026](https://doi.org/10.48550/arXiv.2606.02211)). Because Q216D strips the hint before the facts are written, the fact stage never sees the cue, so this obfuscation route does not arise in the same form; that is worth stating and testing.

## Assessment

### Where Q216D stands

| Q216D element | Closest prior work | Difference |
|---|---|---|
| Strip hint before writing facts | S2A (prompting, 70B) | Q216D fine-tunes a 7B model to do it |
| Answer from facts and name only | Factored decomposition; Faithful CoT; Jia 2026 information flow | Removes the prompt-to-answer path by construction instead of by training |
| Up-weighted fact loss | BCT; FRODO; CSR | Simpler objective, untested against these |
| Edit test for faithfulness | Lanham's adding mistakes | Related, different procedure; numbers not comparable |
| Right-hint cost | S2A; Gupta 2026 (consistency training is not selective) | Same finding; Q216D adds a 7B two-seed measurement |
| Verify-only teacher (hybrid) | None found | Negative result consistent with Gupta 2026 |

Results that are not new: fine-tuning an open 8B model with LoRA against suggested answers (BCT did it on LLaMA-3 8B), and the cost on correct hints, now documented across four training methods. The Q216D hint-copying figures (22.8% to 4.8% raw, pooled over two seeds) cannot be set beside BCT's 23% to 3% until a no-hint baseline is subtracted. Because the Q216D fact stage never sees the hint, part or all of strict_rules' 4.8% may be chance agreement with the hinted number, which a no-hint run would show. What has no direct precedent found in this search: the two-stage pipeline (hint-stripped fact writing plus a facts-only answer model), tested with authority-framed hints in a story-tracking task, with a cheap no-answer-key check (94–96% detection, no false alarms), two seeds, and the negative hybrid result that a teacher allowed only to confirm checked candidates cannot recover right-teacher accuracy.

### Requirements for a paper

1. Cite S2A, factored decomposition and BCT as the direct predecessors, and describe the Q216D rules as a combination of them, not a new mechanism.
2. Report a bias rate with the no-hint baseline subtracted, as BCT does, by running each condition once without the teacher line and counting how often it lands on the would-be hint value. Report the edit test on its own terms rather than as Lanham's measure.
3. Add the obvious baselines on the same task: S2A prompting without fine-tuning, and BCT-style consistency training. Without them a reviewer cannot tell whether fine-tuning or the facts-only stage carries the effect. Also cite Gupta 2026 and Jia 2026, and follow Gupta's advice: report correct-cue results next to wrong-cue results (Q216D already does), and test the teacher line at a new position in the prompt.
4. Keep the mirror architecture out of the claims: the v11 controls attribute the honesty results to the training rules.
5. Publish openly with a full method section, so the specific combination becomes public prior art.
