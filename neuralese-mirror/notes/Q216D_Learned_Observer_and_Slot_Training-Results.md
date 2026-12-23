# Q216D Learned Observer and Slot Training — Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 8, 2026*

Source: a NumPy script and its JSON output, which Nico provided (5 seeds, 1,000 agent steps, 650 observer steps). I read the code and its results; I did not rerun them. The figures below come from the provided JSON.

**Setup.** This is the three-agent game again: senders A and B each write 96 values, VOID and VECTOR, with VECTOR stored inverted and mirrored. The receiver picks 1 of 20 candidates, and the distractors are hard ones, differing in one attribute. An intervention edits one attribute and records the change in the message. An observer learns to name the edited attribute from that change. Replay then reverts the proposed attribute and checks whether the receiver's choice returns. The primary endpoint uses held-out objects and an edit size never seen in calibration (+4). Chance is 1/6.

## Observers (primary endpoint, mean over 5 seeds)

| Observer | Accuracy | Per seed |
|---|---:|---|
| Fixed pressure (dim-5-style sums, |mean| of 24 groups of 8) | 0.649 | .709 .593 .613 .567 .763 |
| Q216D learned, signed | 0.450 | .458 .428 .470 .448 .446 |
| Q216D learned groups | 0.765 | .702 .822 .916 .691 .694 |
| Plain learned groups (shuffled grouping) | 0.798 | .732 .947 .820 .783 .711 |
| Plain dense 24 | 0.891 | .801 .942 .970 .881 .863 |

Q216D groups vs plain groups: mean −0.033, 1 of 5 seeds won. Vs plain dense: mean −0.126, 0 of 5. The script's own verdict, `q216d_layout_benefit`, is **false**. With seen edit sizes, every learned observer scored 0.99–1.00.

## Slot training (agents trained with a penalty on message changes outside the edited attribute's slot)

| Slots | Attribution accuracy | Correct and confirmed / changed choices | Two-attribute swaps faithful |
|---|---:|---:|---:|
| Untrained | 0.340 | 16 / 11,517 | 0 / 5,000 |
| Q216D slots (contiguous) | 1.000 | 11,539 / 11,565 | 5,000 / 5,000 |
| Plain slots (shuffled) | 1.000 | 11,580 / 11,606 | 5,000 / 5,000 |

## Reading

- A fourth independent test agrees with the earlier three: the Q216D layout gives no advantage over an equivalent plain layout.
- Readable, causally verifiable neuralese **can** be produced, but by *training* for it (the localization penalty), not by the layout. Q216D slots and shuffled slots reach the identical result.
- `incorrect_published = 0` is guaranteed by the design here, not earned. The receiver is perfect and each trial edits one attribute, so reverting a wrong attribute always leaves the choice changed, and the code raises an error if confirmation and correctness ever differ. Replay is a sound safety net in this setting, but zero errors from it says nothing about the observer.
- The fixed pressure rule reads intervention *differences* (0.649) far above chance. That fits A2: the rule is a fair summary of changes, not a readout of state.
- Limits: a toy, perfectly factorized task, and slot training needs the attributes to be known in advance. Real models' concepts are not labelled, which is why interpretability work learns dictionaries (sparse autoencoders) instead.
- A defensible use of Q216D is as the *addressing scheme* for a slot-trained, disentangled memory: thruster, density and dimension as names for slots. It is not a source of readability.
