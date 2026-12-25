# Memory-policy benchmark

**Question.** When the label saying who sent a message is sometimes wrong, how should an assistant decide whether to change what it remembers?

**Answer in short.** With 5% of labels wrong, requiring the user to say a change twice cut stored planted changes by 90.6% compared with accepting the newest user statement. Asking the user cut them by 97.5%, at about ten questions per simulated user. Confirm-twice did better on corrections people repeat, and asking did better on corrections said only once. A source that is always mislabelled gets about a quarter of planted changes past confirm-twice.

These are simulated users, structured facts and an idealized person who knows the truth. No language model and no Q216D engine is involved.

**Preprint:** [Resisting planted memories without ignoring the user: a sealed test of memory-update rules when source labels are wrong](https://doi.org/10.5281/zenodo.25638701)

## What is measured

Integrity (planted changes stored or served), adaptability (corrections held and corrections actually made), reliability (wrong answers) and burden (questions per user). See [`results/RESULTS.md`](results/RESULTS.md).

## Test your own rule

Add a class to `rules.py` with a `see(index, time, key, value, label)` method, a name in `RULES` and a line in `build`. Then run `python -B driver.py check --out my_check`, which uses 200 throwaway users and needs no secret. Changing any frozen file means that your copy no longer matches our freeze, so keep our sealed results separate from yours. The sealed test secret is now public, so a new claim needs new secret users.

## Files

- `PROTOCOL.md`: the plan as frozen on December 24, 2026. Its first line says "Private until release" and was left unchanged, because the file is hashed.
- `streams.py`, `rules.py`, `score.py`, `driver.py`: the benchmark. `channel.py` is the project's earlier pressure rule, unchanged.
- `tests.py`: ten groups of checks. `verify.py`: a second scorer that shares no code with the benchmark.
- `freeze.json`: SHA-256 of the frozen files. The hash of this file and of the test secret were [posted before the test](https://github.com/BEPframework/q216d/issues/1).
- `results/`: calibration, the sealed test, both released secrets and the written results.

To check the sealed results with the second scorer: `Q216D_SECRET=$(cat results/test_secret_released.txt) python -B verify.py results/confirmation`
