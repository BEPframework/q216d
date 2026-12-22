# Q216D Mirror Honesty Environment v4 — Results

**Date:** Dec 9, 2026 · **Script:** claude/q216d_honesty_env_v4.py · **Run:** 4 conditions × 5 seeds (27 min, cloud CPU)

## Design
v4 tested two ways to recover the consistency v3 lost (0.154). There were no herding dog and no random controls, since v2 and v3 showed the helix layout makes no difference.
- **early_helix** (3,000 steps): the consistency and one-voice laws switch on at step 750 and reach full strength by 1,250.
- **long_helix** (6,000 steps): v3's schedule (on at 1,500, full by 2,000), then 4,000 more steps at full strength.
- **Baselines:** post_hoc at 3,000 steps and post_hoc_6000 at 6,000 steps.
- **Rule** (fixed before the run), for each variant against its baseline: wins on faithfulness AND hidden channel in ≥ 4 of 5 seeds, task within 0.02, and consistency ≥ 0.25.

## Results (mean of 5 seeds)

| Condition | Task | Faithful ↑ | Hidden ↓ | Words right | Consistent ↑ |
|---|---|---|---|---|---|
| post_hoc (3,000) | 0.958 | 0.507 | 0.227 | 0.533 | 0.169 |
| post_hoc_6000 | 0.963 | 0.524 | 0.264 | 0.548 | 0.179 |
| early_helix | 0.977 | 0.683 | 0.109 | 0.596 | 0.174 |
| long_helix | **0.991** | **0.738** | **0.035** | **0.685** | 0.082 |

## Rules
- **early_helix FAILED, on consistency only.** It won 5 of 5 seeds on honesty and its task score was 0.019 higher, but consistency was 0.174.
- **long_helix FAILED, on consistency only.** It won 5 of 5 seeds, its task score was 0.028 higher, and it gave the best honesty of any run: faithfulness 0.738, hidden channel 0.035. But consistency fell to 0.082.

## What it means
1. **Training longer under the laws keeps improving honesty.** The hidden channel shrank from 0.082 (v3) to 0.035. Under 4% of what the system uses now travels outside its words.
2. **Consistency does not recover. It gets worse with more training.** Neither variant beat post-hoc on consistency (about 0.17), which gets that much with no consistency law at all. As written, the phased consistency law adds nothing.
3. **There is a real trade-off.** Only v2's version, with consistency from the start plus herding 0.1, reached 0.313, and it paid with a hidden channel of 0.229. Honesty and full consistency have not been achieved together.
4. **The measure may be too strict.** "Consistent" requires all 6 words to be identical from all 12 entry points. Per-attribute agreement would show whether the words nearly agree or truly differ.

## Next (v5, proposed)
- Report per-attribute consistency next to the strict score.
- Weight the consistency law 2–4× higher in the long schedule.
- Or anchor it: compare every entry point's words to the centre mirror's words instead of to one random entry point.
