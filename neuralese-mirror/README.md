# Neuralese and mirror tests

"Neuralese" here means the internal vectors a model passes between its layers or between agents, as opposed to words. These tests ask whether storing or sending those vectors in the Q216D layout makes them easier to read, and what the dimension-5 mirror is good for.

## Results

| Test | Finding |
|---|---|
| Latent memory, part A (A1, A2), Qwen2.5-0.5B | The layout stores a hidden state almost without loss. Dimension 5 as a pressure sum compresses the other dimensions and does not concentrate meaning. The up/down disparity between two views carried no more than wrongly paired or random values. |
| Latent memory, part B (B1, B2) | Integrity tests on a stored state. A per-density hash caught 82,944 of 82,944 single-bit flips. |
| Communication test, three agents | Dimension 5 worked as a channel (within 0.6 points of a plain channel of the same size) but was not better than no grouping. Messages sent through Q216D were harder for an outsider to read than plain ones (0.563 against 0.651). |
| Learned observer and slot training | Readable, causally checkable messages can be produced by training for them. Q216D slots and shuffled slots reached the identical result, so the layout is not the cause. |
| Attractor mirror | No attractor made the mirror state more readable. A Lorenz attractor gave a small gain as a disagreement amplifier on 4 of 5 seeds; it is a lead, not a result. |
| Recurrent mirror gate | Comparing the two views and gating on their disagreement cut one-view faults from 50% wrong to 1.4%. Plain smoothing alone already reached 6.6%. Every smoothed version, gated or not, got genuine updates wrong about 17.5% of the time during the change, against 0% for the plain mean. A fault shared by both views is invisible to it. |
| Double helix on a language model | Pairing layers by the helix rule was no better than random pairings at predicting whether the model would be right. |
| Mirror integrity monitor | **The one test the layout passed, and it is a test of grouping.** When a fault was planted in one density, comparing the two views in groups that follow the densities caught it more often than layout-free or random-group detectors. It loses when faults are scattered. The mirror encoding is not the cause: with it removed, all 240 rates are identical (`results/monitor_controls_2026-12-22/`). |

## Conclusion

Across six tests, the Q216D structure did not improve readability over controls. The claim "Q216D makes neuralese readable" is not supported. What held up: near-lossless storage, tamper detection, and comparing two redundant views, in groups that match the faults, when the views legitimately differ by noise. Comparing redundant views is standard fault detection, so the open question is whether the density grouping adds anything on real stored states.

## Limits

- Small models (0.5B) and synthetic tasks.
- Fixed readout rules were tested. A learned readout would beat random slices by construction, so it would not count as evidence for the layout.
- The monitor result used synthetic messages and assumed faults follow densities.

## Folder contents

- `code/`: the scripts. The learned-observer test is `q216d_causal_observer.py`, the recurrent mirror gate is `q216d_mirror_attractor.py`, and `q216d_helix.py` and `q216d_neuralese_safety.py` are the helix benchmark and the communication-safety test. They import each other, so run them from inside `code/`.
- `results/`: JSON outputs and two console outputs. In the causal-observer test, a fixed pressure rule attributed decisions correctly 64.9% of the time against 45.0% for the learned signed Q216D variant. In the helix test, the helix and a matched flat fusion both got all 1,600 visible episodes right.
- `notes/`: the test plan, the dated results notes, and two research maps (`Q216D_Neuralese_Research_Map.html`, and the later `Q216D_Research_Map_2026-12-20.html`).
