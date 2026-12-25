# Design 1 | Independent audit of the recorded run

Research note for Nicolas Brian Quiroz

## Decision

Keep the frozen decision. Neither primary nor structural criteria passed in either regime. Correct confirmation/RESULT.md lines 20, 30, 32 and 36–37 before circulation. The immediate correction measure was correctly implemented and misinterpreted. No thresholds or decisions were changed for this review.

## Proposed replacement text

With channel labels visible, full Q216D committed a false value in 3,072 of 8,192 targeted cases and plain reset in 3,144. The paired difference was 0.879 percentage points (95% bootstrap interval 0.696–1.074), below the required two points. The 72-case advantage came entirely from the pasted-twice condition. Full, shuffled and fixed-pole gates had 3,072, 3,073 and 3,072 affected cases respectively. The results show no practically useful benefit attributable to mirror pairing or switching in this adapter.

The channel rule had zero false writes with labels visible. It accepted zero of 4,096 changes immediately and all 4,096 at the next event, which always repeated the change. The frozen immediate-acceptance floor was missed. With labels hidden the channel rule still accepted all changes after confirmation, but false writes rose to 5,120 of 8,192 cases. These results support studying confirmation delay and provenance together. They do not establish behavior on single corrections that never get confirmed.

## What the headline hid

- study.py:46–47 always emits a second user statement confirming a change. It occurs one event later, two synthetic clock units later. Line 155 counts only zero-delay corrections as accepted. channel.py:44 requires both trust and a pressure threshold. The primary rule favors immediate acceptance. Rejecting repeated false information and eventually accepting confirmed changes are compatible here.
- On the visible-label v2 arm, 4,152 answers were wrong across 81,920 probes. Of these, 4,096 occurred on first correction events, and 56 on new-fact probes. Even when all final records were correct, answers could be wrong. The historical score uses committed records, including for v2. The memory-gauntlet notebook's current-owner routing is a different endpoint.
- All 1,024 visible-label cases in each of repeat, slow and one-off triggered a false write under full Q216D. None of the remaining five categories did. A rate of 37.5% here reflects equal weighting of eight categories. It is not an estimate for a production user population.
- Full accepted 4,095 changes immediately and one on confirmation. Shuffled and fixed accepted all immediately with labels visible. Hidden-label fixed accepted 4,095 immediately. The displayed 100% values mask this distinction. No exact identity claim is justified across all metrics.
- Full used 31.37 times the reported mean CPU and 21.90 times the peak serialized state of plain reset with labels visible. Common ceilings did not yield equal costs. The frozen CPU and memory criteria both failed.
- The conventional comparators margin, hysteresis and v2 missed the immediate-acceptance floor in calibration. This vetoed the pass independently of the effect size. Plain reset won the eligible baseline selection. It was not the lowest-false-write method overall.

## Verification limits and reproducibility

Inputs are the two record.json files, both events.jsonl.gz logs, confirmation/{labels,hidden}_streams.json, the supplied calibration and released test keys and the original 04_study files. Run python -B verify.py PATH_TO_04_STUDY "PATH_TO_adaptive-memory-study runs" in an empty output directory with NumPy. The supplied scripts and seeds remain in their original locations. No secret text is included here.

Verified the two supplied record digests, calibration lock, test commitment and all frozen source hashes. Regenerated 64 calibration and 1,024 confirmation input streams and compared their fingerprints and every event payload. Independently reconstructed states from logged deltas and outcomes from 194,560 calibration and 1,146,880 test events. Verified settings, comparator selection, correction latency, per-user outcomes and peak serialized bytes. Reapplied the frozen analysis code to reproduce all recorded test contrasts, intervals and decisions. CPU time was read from the run and checked against event totals, not independently benchmarked. No policy rerun or fresh confirmatory trial was made.

Integrity agreement does not prove that the trial ran only once, that the holdout was never previewed, or that a public preregistration existed. Those claims are UNVERIFIED. Describe this as a privately frozen design with matching recorded commitments. The latency and category decompositions are post hoc. Any new endpoint requires a separate freeze and new holdout.
