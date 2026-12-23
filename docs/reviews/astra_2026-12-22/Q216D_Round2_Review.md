# Q216D Round 2 | Private review of draft 1

22 December 2026 · Prepared for Nicolas B. Quiroz by ChatGPT (Astra)

**Recommendation: revise before tagging v0.2.0.** The synthetic detector result reproduces. The experiment isolates the value of matching aggregation groups to planted fault locations. It does not establish that mirroring, inversion or Q216D dynamics cause the advantage.

Scope: Q216D_Technical_Report_DRAFT_1.pdf and Q216D_Round2_private_draft_1.zip. Paths are relative to the extracted zip. No changes to either original. No external replication, publication, GPU retraining, new Lean build or cryptanalytic review. Bibliographic identifiers and public release status were not externally checked. UNVERIFIED means the cited level of evidence could not be independently established.

## 1. Abstract and §§7, 9 | Narrow the main claim

**High priority.** See neuralese-mirror/code/q216d_mirror_monitor.py lines 45–73, 76–102. The encoder is a random sigmoid projection to 192 coordinates, without the thruster dynamics. The code stores a noisy second view under an invert-and-reverse transform, then immediately undoes that transform before scoring. Replacing both transformations with the identity gives the same residual algebraically, up to floating-point roundoff. All detectors use this residual. The controlled difference is grouping. Only the Q216D method was scored for location. Remove the comparative claim about superior localization. No method that uses the same correct groups under a different name was tested as a distinct mechanism.

Suggested abstract text:

> In a synthetic two-view message experiment, grouping residuals by the known fault layout detected 98.6% of single-density replacements, compared with 91.6% for the strongest tested detector that ignored that layout. The advantage reversed for scattered replacements. We did not establish an independent benefit of mirror encoding or test whether real faults follow this layout.

**Numerical replication.** The unmodified monitor produced the same parsed JSON, including every seed, summary and threshold, as neuralese-mirror/results/q216d_monitor_results.json. File bytes differ. Five seeds × 20,000 trials per fault. Both prespecified comparisons won on 5/5 seeds, versus a requirement of 4/5. The pass rule compared the global detector and best random grouping. The coordinate comparison is additional. Thresholds are clean calibration quantiles targeting 0.5%, not a measured independent clean-test guarantee. Random best is selected per seed and fault.

| Fault | Groups | Global | Coordinate | Best random |
|---|---:|---:|---:|---:|
| F1 entire replacement | 1 | 1 | 1 | 1 |
| F2 density replacement | .98609 | .90912 | .91630 | .86653 |
| F3 one 8-value group shuffled | .81661 | .41556 | .63730 | .52745 |
| F4 all groups shuffled | 1 | 1 | 1 | 1 |
| F5 scattered | .84804 | .90764 | .91466 | .85881 |
| F6 uniform +0.04 drift | .00971 | .02455 | .00750 | .01172 |
| F7 common error | .00483 | .00580 | .00475 | unavailable |

**Missing negative.** Restore drift and the two ceiling ties. F3 shuffles one pole group, not all 16 values of a density. For F7 say “alarm rates were near the nominal false-alarm rate.” The script evaluates only four selected scores on F7. Replace “no detector noticed.” The combined score in the saved summary is .98351 on F2, .80223 on F3 and .91007 on F5. Distinguish the extra detector from the original rule.

**Location denominator.** Lines 91–99 draw fresh noise for localization, even on trials without an alarm. The reported 99.839% / 94.208% are unconditional forced choices. In a separate post hoc diagnostic, I reused each detection residual for location. I preserved the original fresh-noise calculation and RNG sequence, skipped redundant random-partition scoring and asserted exact agreement with the archived F2/F3 marginal scores for every seed. Results per 100,000 trials:

| Fault | Alarm | Alarm and right location | Right location given alarm |
|---|---:|---:|---:|
| F2 | 98,609 | 98,596 | 99.987% |
| F3 | 81,661 | 81,559 | 99.875% |

Use the last two columns only as new exploratory results. The attached diagnostic runs from the extracted package root. Its per-seed counts are in joint_counts.txt.

## 2. Definition and proof scope | §§2–4, 9

- **Incorrect flip probability.** reservoir-study/q216d_fixed.py:239–252. Below 0.22 the probability is approximately 0.07 × (0.22 − s)/0.22 after the stability update. At s = 0.11 it is 3.5%, at the 0.02 floor about 6.36%. Above or at threshold it is zero. Replace “probability 0.07 per step.” Restoration adds 0.55 on a flip.
- **Counts and timing.** Lines 228–275 and 293–315. Use “216 pole slots across 12 × 9 dimensions.” There are nine formula labels, R2 and R3 coincide numerically, and each center has a three-state observer. The 1 + 0.12(k − 1) multiplier checks out. A flip step retains the pre-flip signal and weights it according to the post-flip label. Explain this explicitly. The output is a magnitude after rotation.
- **Independence.** No direct density-state reads in v3. Conditional draws from one stream allow indirect effects. autonomous-dynamics-study/LINK_COMPARISON_RESULTS.md §1 reports other-density differences in 100% of native-stream trials and 0% under matched draws without links. Replace “never influence each other.” Give the draw convention for each test.
- **Fingerprint scope.** My local run_fingerprint(216,300) gave v2 81d011b7…0c2aec and v3 365b035a…d061b3. Q216D_Fixed-Point_Engine_Notes.md records Kaggle checks for v1 and v2. Cross-platform v3 identity is UNVERIFIED from this evidence. Specify version, seed, steps and platform for each claim.
- **Proof ledger.** Four pairs give 4⁴ = 256 assignments and 3⁴ = 81 codes. Choosing m mixed pairs yields 16,32,24,8,1 codes of sizes 1,2,4,8,16, summing to 256 assignments. The Q32 bounds and two protected steps require the stated change bound, including nonnegative external boost in the default proof. Do not transfer to negative linked boosts. Keep <7 and <2.64 conditional on the external bounds and initial state. Keep the >1.11 recurrence restricted to ideal independent draws. These proofs, the 384,000-update record and their code correspondence are UNVERIFIED in this zip. Only Skip.lean was found. Provide the exact proof bundle, validation JSON and written recurrence argument or immutable file links for each.
- **Reuse.** engine-kai-integrity/oren-studies/mirror_counting_and_reuse/results.json confirms 259,200 → 180,491 calls, 2,560 comparisons and 15.081% median time saved. State that reuse sacrifices independent checks of duplicated evaluations.
- **Activity.** §4 table and both 192/192 comparisons agree with the verifier. 90 up and 102 down refers to switching with restoration enabled. With restoration disabled, median range remains .334 or .311. Say “restoration was the main contributor to the measured variation.” Avoid a sole-cause claim.

## 3. Performance and controls | §5

- **§5.1.** All ten printed NARMA rows agree. Full .7173945 / ESN360 .1460093 = 4.91. Relative gains over disconnected, direct and substitute controls are 31.37%, 24.60%, 24.95%. The 360 figure matches readout width, not dynamical unit count or cost. The 108-unit ESN also wins (.282). Use “structural gate closed, contrasts descriptive.” Failure to earn a pass does not establish no mechanism effect. Include switching off (.711). The linear totals .67 and 32.3 refer to thresholded predictive capacity, not MC40 squared correlations (PROTOCOL.md:64,155). Add delayed parity 49.8% vs 100% and 20-step Mackey–Glass .578 vs linear AR .516 from runs/confirmation/RESULT.md. The first crash and lack of prior inspection are author disclosures, not established by hashes. All eight code hashes, lock and secret commitment match the packaged record.
- **§5.2.** pulse_memory/Protocol.md, Overview.md and results.json support 54.60/54.11/53.62/52.80%, chance 50%, two-point criterion and five timings. State that the alternative matching won at step 154. “No special role demonstrated” is justified. The no-argument replication command needs missing states.npz. Document the engine argument or include snapshots.
- **§5.3.** autonomous-dynamics-study/compare.py:32–38 and compare.json / controls.json. Define spread as mean neighbor response divided by mean source response for pulse 8 at gain 40 over the pulse and next 100 steps. All six printed numbers agree. .756/.758 are pairs alone, not ring-plus-pairs (.367/.355). Linear ring .469 and no-restoration .462 exceed .442 on spread. No-switching .397 shows a descriptive contribution. More spread need not be preferable. “Settled” means below 10% of peak, about 31 vs 24 steps for reset. The linked note flags overshoot at gain 160. Its compiled timing excludes clock signal computation. Say “similar observed spread with lower measured cost.” No equivalence test. The Pulse Lab is a separate demonstration with different settings.
- **§5.4 controller.** engine-kai-integrity/oren-studies/connected_controller/REPORT.md:61–73 supports rounding .999249 to .999. Raw paired tracking RMSE UNVERIFIED. The folder's confirmation.csv concerns monitor alarms. Do not say “tied.” Say “In exploratory retuning, median paired/simple tracking RMSE was 0.999249, with lower RMSE in 23/40 settings and no worse performance on both tracking and command variation in 15/40.” The initial PI comparison was 1.000058. Restore the tradeoff.
- **§5.4 monitoring.** I reran engine-kai-integrity/code/q216d_control_matched_fa.py with the output path redirected to scratch, using monitor.py and its inputs from oren-studies/archives/Q216D_Control_Integrity. See control_log.txt. At the 5% calibration target, observed clean alarms were 7/128 EMA vs 5/128 mirror and 5/128 shuffled. Sensor ramps within one second were 37 vs 20 vs 19. Eventual command-drift detections were 7 vs 3 vs 4, while CUSUM caught 11. Replace “same false-alarm rate” with “same calibration target.” Say EMA led several endpoints, with similar mirror and shuffled results. No universal winner or equivalence was shown.

## 4. Language-model and agent results | §6

- **Double helix.** neuralese-mirror/notes/Q216D_Double_Helix_on_a_Language_Model-Results.md:5–21 supports .667 vs .707, 40 random draws. q216d_helix_colab.py computes a 95th percentile, but the underlying 40 draws are UNVERIFIED. The similarly named q216d_helix_results.json describes an agent experiment. Add the omitted second failure: baseline plus mirror .747 vs baseline plus random p95 .752, with confidence alone .745. Missing P2 obscures the incremental question.
- **Two layers.** neuralese-mirror/results/mirror_v3_partial_output.txt:1–7 explicitly says the run was incomplete when copied. q216d_mirror_v3_colab.py:35–39,124,155–168 applies strict comparisons before printing three decimals. P1 correctness .597 vs .610 and .596 vs .611 clearly misses both times. For P2 first-digit, seed 2 prints .326 vs .326. A rounded tie cannot establish the full-precision outcome. Without that flag a 4/5 pass cannot be excluded for every endpoint. Actual stopping rationale UNVERIFIED. Replace with “Only two projection seeds were archived. The primary mirror scores failed both times. The complete run and all full-precision rule outcomes are unavailable.” Failing to exceed p95 does not imply performance below the median random baseline.
- **Other §6 rows.** See verify.txt for each recomputed value. A1/A2 .9965 and .9929 are held-out reconstruction R², not lossless recovery. Confirmed 1,0,0,1 wins across the four layer/target cells against 4/5 required. Agent accuracies .951 vs .957, readability .563 vs .651, learned .765 vs .798 vs .891, and slot scores 1.0 vs 1.0 agree. Use “similar observed accuracy” without equivalence language. Lorenz warning .662 vs .650 is descriptive. Give the omitted readability cost .443 vs .482. Keep claims scoped to tested probes.

## 5. Other fault findings | §§7–8

- neuralese-mirror/notes/Q216D_Recurrent_Mirror_Gate-Results.md:11–17 and results/q216d_mirror_attractor_results.json. The 50.1%, 6.6% and 1.4% are wrong choices, not detection rates. Mirror-gated flags were 44.7% in that condition. Restore the 82.4% wrong when both views falsely agree and genuine-change errors of 17.6% mirror, 17.5% plain smoothing and 0% instant. Avoid suggesting a benefit of layout without a layout control.
- engine-kai-integrity/oren-studies/integrity_checks/strand.json verifies 416/1,034, 822/930, 0/1,066 and 0/1,200 clean alarms. Denominators are changed outputs. Mirror 338.65 µs vs 1,621.05 µs is 20.9% for the entire checker including partial recomputation. Base already costs 340.1 µs. Same representation grouping matches mirror. Shared-generator detection 0/1,200. Replace the categorical “ordinary hash catches every change” with “For exact copies, compare directly when a trusted reference is available.”
- **Guard.** engine-kai-integrity/notes/kai/Q216D_Guard_Experiment-Encryption_Audit_Follow-up.md:35–47 reports 29.2% accepted under illegal flips with recomputed codes. The 70.8% complement is consistent for that injection. Original raw trials UNVERIFIED. Specify seven simulated network scenarios and restore 100% acceptance under verifier rollback without trusted counter state. Avoid unconditional security language.
- **KAI-01.** UNVERIFIED. No cryptanalytic assessment or trail-bound validation. I cannot assist with that assessment. Remove “proven” and quantitative cryptanalytic claims from this evidence summary. Retain experimental status, lack of independent security review and no demonstrated security advantage.

## 6. Release integrity and attribution | §§10–12

1. The verifier reported 74 checks and zero differences. These are checks against constants, not a parse of the PDF. It includes nonprinted values and prints link results without asserting them. It does not verify timing, every monitor cell, proof artifacts or experiment provenance. Add assertions and nonzero exit on differences. Make the claim “checks selected saved values.”
2. reservoir-study/runs/confirmation/astra_audit/reservoir_verify.py expects ROOT/frozen, and checks the old calibration hash literally. The archive puts the eight files at ROOT. Provide a staging script for the expected folder tree or a separately versioned path fix. Keep the sealed files unchanged. The commitment and calibration lock matched. Distinguish the original and reconstructed seeds 0–2.
3. Document controller paths, missing pulse states, missing proof/validation artifacts and note-only results. Replace “for every study” with an availability table. No external check of v0.1.0 or either Zenodo record. Keep “no outside replication.” A ChatGPT review within this project is not independent external replication.
4. **§12 attribution.** The pulse and controller reproduction notes credit Oren packages. LINK_COMPARISON_RESULTS.md credits Astra's proposals and Claude's implementation. I can confirm my review, recovery of the three reservoir vectors, separate Pulse Lab demo, and this monitor audit. The packaged records do not independently establish who executed every historical run or what fraction of code each assistant wrote. Do not conflate the two link experiments. Ask the author to attest GPU operation and final responsibility.

Suggested wording subject to the author's confirmation:

> Nicolas Brian Quiroz conceived Q216D, directed the work, ran the cloud GPU experiments and made the final decisions. Claude (Anthropic) assisted with implementation, CPU experiments, internal reproductions, analysis and drafting. ChatGPT (OpenAI, referred to in project records as Oren and Astra) contributed study designs and controls, code, mathematical arguments and Lean formalizations, and reviewed the results. ChatGPT also reconstructed three reservoir prediction vectors and reran the synthetic fault monitor. These checks were internal to the project. The author reviewed the manuscript and is responsible for its contents.

The final sentence should be used only after author review. No conclusions from the new joint diagnostic should be represented as prespecified.

## Reproduction files

The companion audit ZIP includes this report and diagnostics. Run python stage.py PATH_TO_EXTRACTED/reservoir-study from a separate scratch directory. It temporarily reconstructs the layout and splits three supplied corrected rows for the archived scorer. This check passed on all 40 predictions, with original seed exceptions 0–2. It is a rescore, not retraining. For joint.py use the archive root as working directory. The pulse-memory replicate.py requires an absolute path to the reservoir-study/q216d_fixed.py version (b9c88e07…), not the different engine-kai-integrity/code copy. Run in a clean scratch directory. That full regeneration was not run here.

Reviewed SHA-256 digests

- PDF 94E4462EB0220BC5FF8760F1530A7120B23486ED468785203C5ECEB10EA6F423
- ZIP 312F82702E9F9C6BF1979CC065C4AC516AB7D557C55FF5968A736BBA8D3E8AE6

