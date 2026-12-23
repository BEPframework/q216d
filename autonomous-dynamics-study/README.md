# Autonomous dynamics (Q216D-L)

**Exploratory. No frozen rule and no held-out test. Not a confirmed result.**

**Question.** The twelve densities in engine v3 share a clock and a random stream but never influence each other. Q216D-L v1 links them. Does that give coordinated behaviour that simpler systems cannot match?

**So far.** A disturbance now spreads to neighbours, fades with distance and settles. Plain reset units with the same links do the same (spread 0.442 against 0.446 at g = 40) at lower cost. Mirror links equal random links. Observer-gated links reduce spread, but simpler rules do it better (`selective-propagation/RESULT.md`), so that lead is closed for this setup.

| File | Contents |
|---|---|
| `SCOUT_RESULTS.md` | First scan of the unlinked engine |
| `LINK_COMPARISON_RESULTS.md` | Ring, mirror, random and observer-gated links against simple units |
| `PROTOCOL_DRAFT.md`, `PROTOCOL_DRAFT_v2.md` | Study drafts, not frozen |
| `linked.c`, `linked.py`, `test_linked.py` | C port of the engine update, checked exactly against the original |
| `pulse-lab/` | Interactive demo by ChatGPT ("Astra") that replays real engine runs; open the HTML file in a browser |

**Run.** Copy `q216d_fixed.py`, `adapter.py`, `tasks.py` and `reservoirs.py` from `../reservoir-study/` into this folder. Build with `gcc -O3 -march=native -shared -fPIC -o liblinked.so linked.c -lm`, then run `python test_linked.py`, `python compare.py` and `python controls.py`. Needs numpy.
