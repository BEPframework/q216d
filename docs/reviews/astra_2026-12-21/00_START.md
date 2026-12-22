# Q216D private review | astra_2026-12-21

Nicolas B. Quiroz, MD · Itoshiro Zuna LLC. Review of the draft only. No publication or edits to the originals.

1. **Lean.** See 01_Build.md and raw 01_lake.txt. All seven targets passed. Build success covers the formal model and theorems as stated.
2. **Gauntlet.** See 02_Gauntlet.md and 02_table.csv. The notebook denominator is 60 cases per seed. Final v1 and v2 totals are 36 and zero. Individual categories are inferred. The statement that no false value was served is false. See the audit for exact scopes.
3. **Review.** See 03_Review.md before release. The primary Qwen accuracy figures reproduce. The edit intervention uses an altered ground-truth fact table. Correct the Gauntlet, R4 cohort and v6 claims. The ledger separates row-level checks, aggregates and UNVERIFIED claims. For reproduction use Python 3.11+ and original v2 paths. Keep the two numerical output logs separate from interpretation.
4. **Frozen study.** See 04_study/PROTOCOL.md and RUN.md. The intact freeze.json was checked after the pilot. Only the pilot ran. Every arm and setting ran in both label conditions with deterministic non-timing replay checks. Outcome estimates are deliberately omitted. pilot/record.json documents the smoke run. No calibration or held-out secrets were created. No public preregistration took place.

## Input archive SHA-256

- Q216D_release_2026-12-20_v2.zip  2d0344db4348d75a9023cb1acda63070beb7ac354fa362f63a13f08cbeda7955
- OREN_Bridge_2026-12-20.zip  f182723c771a1f2f097fca94c81ee24e91007259fefb01889bc3be6aadffdeb4
