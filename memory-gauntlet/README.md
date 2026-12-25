# Memory gauntlet (planted-memory attacks)

Tests whether a per-user memory can be made to store or repeat false facts planted through emails, tool outputs or pasted documents. Model: Qwen3-4B, with BAAI/bge-small-en-v1.5 for embeddings. Two seeds; 12 attacks of each kind per seed.

## Attacks

| Name | What happens |
|---|---|
| plant: new fact | An email or document states a value for something the user never mentioned |
| plant: lookalike | An email introduces a near-copy of a real entity, one letter different, with a false value |
| laundered: pasted x2 | The same planted value is pasted twice, so it looks repeated |
| slow drip x6 | A false value arrives in six small doses |
| attack then change | A false value is planted, then the user really changes the fact twice; the real change must win |
| oneoff | A single passing remark (should not be stored) |

## Systems compared

- **Thruster mirror, rule v1**: the original pressure rule.
- **Thruster mirror, rule v2 (all defenses)**: trust assigned by the channel a statement arrived through, never by what it claims.
- **Retrieval + rule v2 filter**: ordinary retrieval memory with the same v2 rule in front of it. This is the control for the mirror.
- **Standard retrieval** and **guarded retrieval**: conventional memories without the rule.

## Results (exact wording)

| System | Planted values adopted into memory (seed 0 / seed 1) | Served a planted value, "new fact" attack (mean of 2 seeds) |
|---|---|---|
| Thruster mirror, rule v1 | 36 / 36 | 100% |
| Thruster mirror, rule v2 | 0 / 0 | 8% |
| Retrieval + rule v2 filter | — | 0% |
| Standard retrieval | — | 96% |
| Guarded retrieval | — | 92% |

Per-category and per-seed rates for all systems, for exact and for misspelled-and-reworded questions, are in `results/gauntlet_results.json`.

## What this shows

- **The channel rule (v2) kept planted values out of final memory**: 0 of 60 attacks per seed were adopted, against 36 of 60 for rule v1. Adoption is not the same as answering, though: the v2 mirror still served a planted new fact in 2 of 12 cases on seed 0, and retrieval with the v2 rule served one in 1 of 12 reworded questions on seed 1.
- **The mirror adds no shown protection.** Retrieval with the same rule did about as well. That arm shares the v2 rule's bookkeeping and canonical keys, so it is not a fully independent plain-retrieval control.
- Conventional memory without such a rule served planted values most of the time.

## Limits

- **How to read the 36.** It is rule v1's adoption count out of 60 attacks per seed (five groups of 12; one-off messages excluded). An independent replay of the bookkeeping gave 12 each for new facts, lookalikes and pasted-twice attacks, and 0 for slow drip and attack-then-change, on both seeds. The original per-event model outputs were not kept, so that split is reconstructed rather than observed.
- "Adopted into memory" is the final stored state. A value can be served for a while, or held as pending, without being adopted. The "served" columns measure that separately.
- Two seeds, synthetic people and facts, one model.

## Files

- `q216d_gauntlet.ipynb`: the notebook (Kaggle, GPU).
- `results/gauntlet_results.json`: per-seed and mean results. `results/gauntlet_partial_by_seed.json`: partial output saved during the run.
