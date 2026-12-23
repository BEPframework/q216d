# Q216D | Credit, scope and a reproducible counting result
Research record prepared December 14, 2026 for Nicolas B. Quiroz, MD, independent researcher, Itoshiro Zuna LLC.

## Suggested attribution for a public release

“Nicolas B. Quiroz, MD developed the Q216D design documented here. Its thruster model organizes twelve densities of nine dimensions, with complementary VOID and VECTOR choices, a central observer and evolving stability. This release documents the specific model and the experiments used to test its limits. The implementation and numerical studies used AI assistance. The release makes no claim of global priority, superior encryption or general computational superiority.”

Before release, identify individual human contributors and their roles from the actual development history. Credit the fixed-point port, experiment design, AI-assisted code and reproduction reports separately. The supplied rerun reports describe cross-environment reproducibility. Independent human review remains open. No public submission was made.

## Evidence by version

- **March 19, 2026 UTC.** [BEPframework commit f91f514](https://github.com/BEPframework/q216d-tokamak-simulation/blob/f91f51446e7468e767fb5eb7bf865ca4cc6bd4f7/index.html) names Nicolas B. Quiroz, MD and contains a 216-column simulation. It supports use of the Q216D name and a particular implementation. I did not find the complete paired engine there. A commit date alone cannot date public visibility. [The author's website](https://nicolasquirozmd.com/) lists [a March platform DOI](https://doi.org/10.5281/zenodo.18926912) and ORCID 0009-0003-8431-0048. The DOI archive contents and live ORCID record could not be independently read in this review.
- **July 16, 2026 saved copy.** Q216D Engine.md describes twelve densities, nine dimensions, two threads, changes in stability and the fifth dimension as mirror. It distinguishes the campus visualization from operational data. SHA-256 6a029b7bb3220695ae71eb605ed31461e1bd01336be75fd1fe157fa739f253c7.
- **September 6, 2026 saved copy.** Q216D_engine_core_v2.html explicitly defines the reverse pairs at line 272 and the active representation selection at lines 286–288. R2 has an extra phase of 0.5 and the center skips ordinary updates. SHA-256 19e45bd52301d34f6d8a052eb4b5c0c1017505d5b2a6f72c261029a3b4bae88a.
- **December 2026, fixed-point v3.** See results.json for the exact SHA-256. R2 and R3 are identical real functions. R5 has an observer update. R9 reads the prior density magnitude. Version-specific behavior must not be backdated.

Saved-copy dates establish evidence available in the project. They do not establish first conception, public disclosure or sole authorship.

## Originality search

I searched the indexed web for Q216D with Quiroz, VOID/VECTOR, mirror and thruster, the exact scaffolding paper title in the July note, and combinations of 12 densities, 9 dimensions and central observer. I also checked indexed GitHub, Zenodo and arXiv results and examined the linked repository. I found no independent earlier source describing the complete combination in the results reviewed. This was a targeted search, without comprehensive full-text coverage, non-English searching or access to unpublished work. Differently named equivalents are possible.

Relevant precedents include [observer-based synchronization of chaotic systems, 1996](https://doi.org/10.1103/PhysRevE.54.4803), [hysteresis-based switching for supervisory control, 2003](https://www.eng.yale.edu/controls/2003/hysteresis.automatica.pdf), [symmetry and reduced network models](https://arxiv.org/abs/1710.05251), [algorithm-based fault tolerance, 1984](https://people.bordeaux.inria.fr/gaupy/ressources/teachings/2019/algo_hpc/articles-2019/abft.pdf), and [FFT checksums](https://arxiv.org/abs/2412.05824). These overlap with individual ideas. The central observer in Q216D is not automatically equivalent to a state estimator in control theory. Reusing equal computations is a familiar optimization, also seen in [compiler redundancy elimination](https://www.llvm.org/doxygen/NewGVN_8cpp.html).

## Exact result for the default December v3 engine

One density has eight binary noncentral choices and one fixed representation R5. For this count, ignore the observer label, continuous state, weights and ordering of lanes. Count the multiset of active formula labels before stability updates. Treat R2 and R3 as one formula.

**Proposition.** The 256 labeled pole assignments give exactly 81 distinct unordered formula multisets. Including R5, the number of distinct formula evaluations required per density is between four and eight.

**Proof.** For each pair (d, 10−d), d = 1, 2, 3, 4, the two selected labels can be two low labels, two high labels or one of each. All four pairs can be set independently, giving 3⁴ possibilities. Even after merging R2 and R3, the respective counts of R9, R8, R7 and R6 uniquely recover the high-label count for every pair. There can be no further merging of these multisets. The four pairs need at least four distinct labels before the R2/R3 merge. One merge can remove one label and R5 adds one. For the upper bound, using all eight noncentral labels forces the merge, leaving seven plus R5. Both bounds are attained, as enumeration shows.

| Calls including R5 | Assignments |
|---:|---:|
|4|4|
|5|36|
|6|92|
|7|92|
|8|32|

The uniform average is 6.4375. This is a combinatorial average over assignments. It is not a model of the generator distribution. The result does not reduce all engine states to 81 or quantify cryptographic entropy. Pole locations, individual stabilities and post-flip routing still matter. The count concerns distinct formula labels, not a lower bound on every possible computation.

## Reuse experiment

The optional implementation shares only a computed signal within the same density and step, leaving each lane's updates, random draws, observer behavior, flip counts and compassion increments separate. Each step clears the cache. The default engine has equal representation parameters within a density, equal scaled time and a common previous magnitude. Modified lane parameters or different inputs invalidate this shortcut. Reuse also means one calculation error can affect both lanes. Do not treat these shared results as independent redundancy.

Eight seeds and eight paired time offsets, 320 consecutive steps each. Reference and reuse updates were timed in randomized order. Comparisons occurred after each step outside timing. They cover engine time and count, generator state, full trit code, complex outputs, magnitudes, density terms and per-lane signal, stability, state, observer label, flip count, compassion and prior magnitude. Every comparison passed. After 20 warm-ups per run, calls fell from 259200 to 180491 across 2400 steps, a 30.37% reduction. The median of eight relative reductions in median update time was 15.08%. These are local Python measurements against the same unoptimized engine. No general speed, memory or fault-tolerance advantage follows.

Run python mirror_count.py for the standalone proof check. Run python reuse_test.py in the replication folder for the timing experiment. Assertions must remain enabled. Benchmark timing varies by machine.

## Two claims to retire

**Stronger encryption.** KAI v2 and v3 use standard primitives for key derivation, authenticated encryption and signatures. See [AES-GCM-SIV](https://www.rfc-editor.org/rfc/rfc8452) and [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final). State organization and joint key handling are system contributions. The fault tests supply no evidence of stronger confidentiality. An incremental security claim would need a defined security property, threat model and comparison with the same protocol without Q216D.

**Universal superiority.** The standard weighted FFT check and conventional smoothed control residual already supply counterexamples to a blanket claim across the tested adaptations. Those tests do not settle all possible applications of the original engine. Report the bounded v3 optimization above separately.

## Release boundary

Released as part of the Q216D repository: code under MIT, text under CC BY 4.0. The replication folder holds the engine version these results were produced with.
