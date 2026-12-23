# Selective propagation: result (exploratory, 22 December 2026)

Rule in `PLAN.md`, written before the run. 1,920 paired trials, gain 40.

| System and link rule | Single response (lower = contained) | Shared response (higher = followed) | Selectivity [95% CI] |
|---|---|---|---|
| Q216D, plain links | 0.440 | 0.754 | 0.857 [0.851, 0.863] |
| Q216D, wrong observer | 0.391 | 0.660 | 0.844 [0.834, 0.854] |
| **Q216D, observer gate** | 0.326 | 0.653 | **1.000 [0.986, 1.014]** |
| Q216D, difference gate | 0.277 | 0.588 | 1.061 [1.047, 1.075] |
| Q216D, median rule | 0.256 | 0.698 | 1.361 [1.342, 1.382] |
| Plain reset units, plain links | 0.445 | 0.787 | 0.885 [0.880, 0.890] |
| Plain reset units, difference gate | 0.270 | 0.615 | 1.137 [1.127, 1.147] |
| Plain reset units, median rule | 0.224 | 0.756 | 1.691 [1.668, 1.715] |

- Condition 1 passed: the observer gate beat the wrong-observer gate by 0.156 [0.142, 0.170]. The observer carries real information about disturbances. Its interval includes 1.0, the approximate value for a purely proportional response, so it is not shown to favour shared changes beyond that reference.
- Condition 2 failed: it lost to the difference gate and to the median rule, on Q216D and on plain reset units.

**Decision under the rule: the lead is closed for this setup.** The median rule contained single disturbances better and passed shared changes better than the observer gate, and it worked better on plain reset units than on Q216D.

**Limits.** One ring, one gain, one pulse size and length. A shared change was two neighbours pulsed at once. Other definitions of useful and harmful changes were not tested.

**Rerun.** Copy `q216d_fixed.py` from `../../reservoir-study/` and `linked.c`, `linked.py`, `compare.json` from `..` into one folder with these files. Build with `gcc -O3 -march=native -shared -fPIC -o libsel.so sel.c -lm` and `gcc -O3 -march=native -shared -fPIC -o liblinked.so linked.c -lm`, then run `python sel.py`. Needs numpy.
