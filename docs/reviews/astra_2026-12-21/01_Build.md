# Lean build

Working copy of Q216D_release_2026-12-20_v2.zip, q216d/formal/q216d_mirror. Ran lean --version and lake build with the portable 4.24.0 toolchain in the audit directory. Both commands returned 0. Exact combined stdout and stderr for Lake are in 01_lake.txt. The Python capture wrapper hit a Windows console encoding error only when echoing the already-saved UTF-8 Lake report. It had recorded exit code 0 and the complete successful build. No source patches were applied. The original archive is unchanged.

| Target | Result | Exact build line |
|---|---|---|
| Mirror | PASS | ℹ [10/15] Built Mirror (33s) |
| MirrorCounts | PASS | ℹ [14/15] Built MirrorCounts (48s) |
| GeneralCounts | PASS | ℹ [12/15] Built GeneralCounts (48s) |
| Dynamics | PASS | ℹ [6/15] Built Dynamics (33s) |
| Feedback | PASS | ℹ [8/15] Built Feedback (33s) |
| Skip | PASS | ℹ [2/15] Built Skip (32s) |
| Swing | PASS | ℹ [4/15] Built Swing (32s) |

Lean (version 4.24.0, x86_64-w64-windows-gnu, commit 797c613eb9b6d4ec95db23e3e00af9ac6657f24b, Release)

info: q216d_formal: no previous manifest, creating one from scratch
info: toolchain not updated; already up-to-date
ℹ [2/15] Built Skip (32s)
info: Skip.lean:63:0: 'Q216D.Skip.one_skipped' does not depend on any axioms
info: Skip.lean:64:0: 'Q216D.Skip.no_constant_tail' depends on axioms: [propext, Quot.sound]
ℹ [4/15] Built Swing (32s)
info: Swing.lean:58:0: 'Q216D.Swing.gaps' does not depend on any axioms
info: Swing.lean:59:0: 'Q216D.Swing.floor_after_thirteen' depends on axioms: [propext, Quot.sound]
info: Swing.lean:60:0: 'Q216D.Swing.recurrent_jump' does not depend on any axioms
ℹ [6/15] Built Dynamics (33s)
info: Dynamics.lean:100:0: 'Q216D.V3.no_flip_next_two' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Dynamics.lean:101:0: 'Q216D.V3.observer_bounds' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Dynamics.lean:102:0: 'Q216D.V3.retain_at_high_boundary' depends on axioms: [propext, Quot.sound]
ℹ [8/15] Built Feedback (33s)
info: Feedback.lean:96:0: 'Q216D.Feedback.inactive_cap' depends on axioms: [propext, Quot.sound]
info: Feedback.lean:97:0: 'Q216D.Feedback.gain_sensitivity' depends on axioms: [propext, Classical.choice, Quot.sound]
info: Feedback.lean:98:0: 'Q216D.Feedback.total_bound' depends on axioms: [propext, Quot.sound]
info: Feedback.lean:99:0: 'Q216D.Feedback.bounded_run' depends on axioms: [propext, Quot.sound]
info: Feedback.lean:100:0: 'Q216D.Feedback.probe_not_fixed' depends on axioms: [propext, Quot.sound]
ℹ [10/15] Built Mirror (33s)
info: Mirror.lean:127:0: 'Q216D.exactly_81' depends on axioms: [propext, Quot.sound]
info: Mirror.lean:128:0: 'Q216D.merge_preserves_classes' depends on axioms: [propext]
ℹ [12/15] Built GeneralCounts (48s)
info: GeneralCounts.lean:100:0: 'Q216D.General.count_mixed' depends on axioms: [propext, Classical.choice, Quot.sound]
info: GeneralCounts.lean:101:0: 'Q216D.General.ways_eq' depends on axioms: [propext]
ℹ [14/15] Built MirrorCounts (48s)
info: MirrorCounts.lean:63:0: 'Q216D.fibre_size' depends on axioms: [propext]
info: MirrorCounts.lean:64:0: 'Q216D.distribution' depends on axioms: [propext]
info: MirrorCounts.lean:65:0: 'Q216D.mem_allAssign' depends on axioms: [propext, Quot.sound]
Build completed successfully (15 jobs).
