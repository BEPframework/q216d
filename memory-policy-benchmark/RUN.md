# How to run

Python 3.11 or later with NumPy. Run from this folder. If `PYTHONSAFEPATH` is set, unset it. Every output folder must be new.

1. **Checks.** `python -B tests.py`, then `python -B driver.py check --out check1`. These use fixed throwaway users and need no secret. Nothing is tuned from them.
2. **Freeze.** The owner creates the test secret (24 or more characters) and shares only its SHA-256. `freeze.json` then records the SHA-256 of every file listed in `driver.py`.
3. **Calibration.** Set `Q216D_SECRET` to a separate calibration secret and `Q216D_TEST_SHA256` to the owner's hash. Run `python -B driver.py cal --out calibration`. Record the printed hash. Calibration only picks one setting for each conventional method.
4. **Test, once.** The owner releases the secret. Set `Q216D_SECRET` to it, keep `Q216D_TEST_SHA256`, set `Q216D_LOCK` to `calibration/record.json` and `Q216D_LOCK_SHA256` to its hash. Run `python -B driver.py test --out confirmation`.

5. **Second scorer.** With `Q216D_SECRET` still set, `python -B verify.py confirmation` recomputes the numbers behind Tests A and D from the raw messages with separate code.

Outputs: `record.json` (settings, decisions, every rate with its interval, costs), `users.jsonl.gz` (each user, rule and condition) and `streams.jsonl.gz` (every message, with the scoring fields).

The hashes show that files did not change after the freeze. They cannot prove that the test ran only once.
