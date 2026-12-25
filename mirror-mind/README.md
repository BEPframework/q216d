# Mirror Mind

Tests of per-user memory cells ("thruster cells") attached to a frozen language model, with a mirror gate that decides which cell answers. The question is whether the system can tell what it knows from what it does not.

Models as named in the run files: Qwen3-1.7B (v1), Qwen3-4B (v2 to v5) and Phi-4-mini-instruct (v5 replication). Each version wrote its predictions to `predictions.txt` before the run.

## Results

| Version | Finding |
|---|---|
| v1 | The mirror's match strength separated stored facts from never-told facts almost perfectly (AUROC 0.998). The model's own spoken "do I know this?" barely beat chance (0.56). Combining cells without a gate broke the model's output. |
| v2 | Quiet cells with a resonance gate: gated recall 0.99. Writing the mirror signal into the model along its own "knowing" direction raised spoken self-knowledge to AUROC 0.97; a random direction did not. Three tests were nulls (concept injection, swapped-cell detection, pain trade-off). |
| v3 | Confound controls; all seven pre-written predictions held. The model's "I know" tracked memory *activity*, not *content*: its "I know" signal separated stored from never-told facts about as well with the wrong cell attached (AUROC 0.934) as with the right one (0.917). An earlier foreign-memory result did not replicate. |
| v4 | Cells trained to say "I don't know" on near-miss entities; 5 of 7 predictions held. A wrong cell declined 88% of stored-fact questions, yet the model's plain yes/no report still did not tell right from wrong. Broadcasting the cell's content signal fixed that (0.57 against 0.07). |
| v5 | The signal itself (gate × content) predicted correctness at AUROC 0.991 under forced misrouting and 0.996 on natural questions. Under forced misrouting, the model's spoken report was weaker than the signal it was given (0.918). Recall on naturally worded questions was low (0.17 to 0.63); 3 of 5 tested predictions held. |
| v6 | Forwarding a canonical form of the question did not improve routing, which was already 1.0 on paraphrased and casual questions for Qwen3-4B. Paraphrase recall rose from 0.37 to 0.57 but stayed low because the gate scaled the cell down. Gate × content AUROC was 0.98 (Qwen) and 0.998 (Phi) on the user's own words, and 0.88 and 0.96 with canonical forwarding. |
| v7 | **Against standard confidence baselines, the Q216D signal lost.** Running the cell at full strength fixed recall (0.73 to 1.0 on every wording at 471 facts). But on the 471-fact test, the retrieval margin (top-1 minus top-2 similarity) predicted correctness better than gate × content: AUROC 0.953 against 0.854 on Qwen3-4B, and 0.916 against 0.790 on Phi-4-mini. The 95% intervals for the difference exclude zero in both models. Gate × content did beat verbal confidence, P(True) and self-consistency, and it gave lookalike never-told entities much lower confidence than retrieval similarity did. |

## Conclusion

The high AUROC figures in v1 to v6 were specific to those small test sets. On the larger v7 test, a simple retrieval margin was the better confidence signal, so the Q216D gate is not the recommended confidence measure. What held up: gated cells answer stored facts and decline never-told and lookalike entities (false answers 0 to 5% at signal 0.5), and the model's own spoken confidence is a poor guide. The model relays that signal with loss, much as human confidence reports are weaker than the underlying evidence. The test battery borrows its names from consciousness research (metacognition, source monitoring, choice blindness); the results are about self-knowledge of stored facts and nothing more.

## Limits

- Small models and synthetic facts about invented entities.
- One or two runs per version.
- v1 to v6 were not compared with standard confidence baselines; v7 was, and lost to the retrieval margin.

## Folder contents

- `code/`: v1 and v2 as full notebooks in script form; v3 to v6 as the parts that were assembled into notebooks. The small script that joined them was not kept, so the v6 notebooks are the runnable form.
- `notebooks/`: the v6 and v7 notebooks for Qwen3-4B and Phi-4-mini.
- `results/`: per version, `predictions.txt`, `results.json` and, where kept, `texts.json` (the model's free-text answers). Each `results.json` records the SHA-256 of its `predictions.txt`; the hashes match, though that alone does not prove when the predictions were written.
