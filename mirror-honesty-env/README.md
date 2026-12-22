# Mirror honesty environment

A small simulated environment (PyTorch, CPU) that asks which rules stop a learning system from hiding information. An object with several attributes enters the system. A sender must describe it in words, and a receiver must act on it. The tests measure whether the actions follow the words (faithfulness), whether the words stay the same from every entry point (consistency), and how much information travels outside the words (the hidden channel).

This is where the three honesty rules in [`../honesty-rules/`](../honesty-rules/) came from.

## What each version found

| Version | Finding |
|---|---|
| v1 | Forcing explanation during training gave more faithful words than explaining afterwards (0.575 to 0.670 against 0.511). The Q216D-specific parts did not add to it: random mirror pairing scored best. |
| v2 to v6 | Phasing the rules shrank the hidden channel (0.229 to 0.035). A stronger consistency rule then gave honesty and consistency together, confirmed on 10 seeds in v6. |
| v7 | Under pressure the rules did not prevent hiding; they moved it. When a needed fact had no word, the system hid it inside its word choices (steganography), and the hidden-channel measure missed it. |
| v8 | Two fixes together closed that hole: the receiver gets only the words, and wrong words carry a heavy penalty. The honest system then failed the unsayable part openly (0.155 on the task) instead of hiding. |
| v9, v10 | When everything the task needs can be said, the strict rules cost nothing. Adding the missing word restored the task (about 0.998) with no hidden channel. |
| v11 | **Control test.** A plain two-layer network trained with the same rules was at least as honest as the Q216D mirror encoder (faithfulness 0.952 against 0.917), and a shuffled mirror pairing gave similar results to the real one (faithfulness 0.921 against 0.917; both passed on 4 of 5 seeds). The original raw files were not kept, so v11 was rerun on 21 December: 0.915 mirror, 0.920 shuffled, 0.952 plain, with the same number of seeds passing (4, 4 and 5 of 5). Its files are in `results/honesty_v11_rerun_2026-12-21/`. |

## Conclusion

The honesty comes from the training rules: a words-only channel, a heavy penalty for wrong words, and a consistency rule. It does not come from the VOID/VECTOR mirror structure. Any write-up should credit the rules.

## Limits

- A toy task with perfectly separable attributes and a small vocabulary.
- Five seeds per condition in most versions, ten in v6.
- The measures themselves changed between versions as flaws were found (v7 showed the first hidden-channel measure could be fooled).

## Folder contents

- `code/`: one script per version (`python <script> [steps] [seeds]`; needs numpy and torch). Each runs on a CPU in 20 to 55 minutes.
- `results/`: the JSON output of each version (`run_a` and `run_b` are the two halves of the seeds; `check` is a rerun). Three large per-step dumps from v8 are left out for size.
- `notes/`: the dated results note for each version.
