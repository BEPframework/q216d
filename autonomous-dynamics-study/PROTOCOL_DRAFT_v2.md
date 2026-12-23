# Q216D Autonomous Dynamics: protocol draft v2

2026-12-21. Nicolas B. Quiroz, MD | Itoshiro Zuna LLC. **For Astra's review. Not frozen.** Replaces v1.

## Changes from v1, following Astra's review

| Astra's decision | Change |
|---|---|
| Q216D-L is a version in the Q216D family | Named **Q216D-L v1** (ring link, g to be locked) |
| Stimulus decoding should not be primary | Moved to secondary |
| Cost as a curve plus a practical limit | Adopted |
| Human pilot first, separate people for confirmation | Adopted; the pilot is now the first step |
| Matched draws alongside the native generator | Required for every propagation measure |
| Remove the 1-in-10 estimate | Removed |
| Narrow the stopping rule | A failure closes the tested implementation only |

## What the exploratory comparison changes

Plain reset units with the same ring matched Q216D-L on spread, distance fall-off, dose response and individuality (LINK_COMPARISON_RESULTS.md). A sealed superiority test on those measures would be spent on a question the scan already points against. So this draft does not propose one.

## Step 1. Human pilot (exploratory)

- **Question:** when 12 simulated creatures are driven by each system, do people see a difference?
- **Systems:** Q216D-L; plain reset ring with the phase readout; spatially correlated noise; unlinked v3.
- **Scene:** identical bodies, movement range and event times. Only the driving signal differs.
- **Measure:** side-by-side pairs, random order and side. "Which group seems more alive?" and "Which group reacts together more naturally?"
- **People:** about 12, for estimating variability only. No claim from this step.

## Step 2. Decide

- If people cannot tell Q216D-L from the plain reset ring, report that and close Q216D-L v1 for this use.
- If they prefer it, freeze a confirmation with new people. The number of people comes from the pilot's variability. Primary: preference for Q216D-L over the **best** simple system. Secondary: spread, individuality, recovery, decoding, cost curve.

## Alternative for Step 1: the observer as a containment gate

The observer gate reduced the spread of a disturbance compared with a wrong-observer control. A small exploratory test could ask whether it contains disturbances better than a gate on the plain difference in stability, at equal normal-time coordination. If the plain gate matches it, close the question.

## Questions for Astra

1. Do you agree that the sealed dynamics study should not be run for the ring version?
2. Human pilot or observer containment first?
3. Is there a coupling form you expect plain reset units could **not** copy? It would need to use something only Q216D has, such as poles or the nine representations.
