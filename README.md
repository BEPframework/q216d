# Q216D research code: engine, memory benchmark, architecture tests, honesty rules and formal proofs

Q216D is a layered state architecture, independently conceived and designed by Nicolas Brian Quiroz, Independent Researcher. This repository holds its definition, a reproducible engine, machine-checked proofs, controlled tests, and a study of training rules for faithful reasoning in language models. Every result is reported, whether or not it favoured the design. Not peer reviewed.

This is version 0.3.0. Version 0.1.0 covered three training rules for faithful reasoning in language models, the simulated environment they came from, the definition of Q216D and machine-checked proofs. Version 0.2.0 added the engine, the tests of the architecture and a technical report. This version adds the memory studies and a benchmark for memory-update rules.

**Preprint:** Quiroz, N. B. (2026). *Cue-free training and a facts-only answer stage for hint-resistant reasoning in 7B language models: mixed results against untuned baselines.* [doi.org/10.5281/zenodo.25541591](https://doi.org/10.5281/zenodo.25541591)

**Memory preprint:** Quiroz, N. B. (2026). *Resisting planted memories without ignoring the user: a sealed test of memory-update rules when source labels are wrong.* [doi.org/10.5281/zenodo.25638701](https://doi.org/10.5281/zenodo.25638701)

**Technical report:** Quiroz, N. B. (2026). *Q216D: a layered state architecture with a reproducible engine, proofs and controlled tests.* [doi.org/10.5281/zenodo.25575706](https://doi.org/10.5281/zenodo.25575706). Also in [`report/`](report/).

**Archived code, v0.3.0:** [doi.org/10.5281/zenodo.25638790](https://doi.org/10.5281/zenodo.25638790). Earlier versions: v0.2.0, [doi.org/10.5281/zenodo.25588837](https://doi.org/10.5281/zenodo.25588837), and v0.1.0, [doi.org/10.5281/zenodo.25515341](https://doi.org/10.5281/zenodo.25515341)

## Main findings

| Folder | Question | Short answer |
|---|---|---|
| [`honesty-rules/`](honesty-rules/) | Do three training rules keep a language model's answer tied to its written facts, and away from a misleading "teacher" hint? | Mixed. In fine-tuned Qwen2.5-7B, a facts-only answer stage followed a changed fact table on 600 of 600 stories. But the untuned model did not need the rules and was about 14 points more accurate. On OLMo-2 7B (one seed) training helped, mostly from clean training and not from the other two rules. |
| [`mirror-honesty-env/`](mirror-honesty-env/) | In a small simulated environment, which rules stop a system from hiding information? | A words-only channel plus a heavy penalty for wrong words. A plain network with the same rules was at least as honest, so the effect comes from the rules and not from the Q216D mirror structure. |
| [`formal/`](formal/) | What can be proved about Q216D? | Seven Lean 4 files build without gaps. They cover mirror counting and bounds on the engine's update rule. |
| [`reservoir-study/`](reservoir-study/) | Does the engine work as a reservoir computer? | Yes, in that it responds to its input. But its error was 4.9 times that of a standard network. |
| [`neuralese-mirror/`](neuralese-mirror/) | Does the layout make internal model signals readable? Can it detect faults? | Not readable in the tests we ran. Grouping by density helped detect faults planted along density boundaries. The mirror encoding gave no measured benefit. |
| [`autonomous-dynamics-study/`](autonomous-dynamics-study/) | Do linked densities do something simpler units cannot? | A disturbance spreads, fades and settles, and the observer carries real information about it. Simpler rules did the same or better in our tests. |
| [`engine-kai-integrity/`](engine-kai-integrity/) | The engine, its fault checks, and experimental cryptography | The engine is reproducible. The checks are instances of known methods. **The cryptography is experimental and unreviewed: do not use it to protect real data.** |
| [`memory-policy-benchmark/`](memory-policy-benchmark/) | When source labels are sometimes wrong, how should an assistant update its memory? | Sealed test, 1,024 simulated users. Needing the user to say a change twice cut planted changes by 90.6%, and asking the user cut them by 97.5%. The better policy depends on how often people say a correction only once. Our own earlier "pressure" rule lost. |
| [`adaptive-memory-study/`](adaptive-memory-study/) | Does the Q216D engine help memory resist false updates? | No useful benefit over a plain counter. |
| [`memory-gauntlet/`](memory-gauntlet/) | Can facts planted through emails or documents enter a language model's memory? | Yes, with conventional retrieval. A rule based on the source of a message kept them out of final memory, with correct labels. |
| [`mirror-mind/`](mirror-mind/) | Can a system tell what it knows from what it does not? | Partly. On the larger test, a simple retrieval margin was the better confidence signal. |
| [`learner-pilots/`](learner-pilots/) | Does an evidence-gated record help with student data? | It almost never revoked a real skill after one bad session, but certified about 2 points more skills that did not hold up. |
| [`docs/`](docs/) | How is Q216D defined, and what has been corrected? | The design document, with a warning on two sections that did not hold up, and the list of corrections. |

**We found no task on which the full Q216D engine beats a conventional method.** The language-model experiments in `honesty-rules/` and the test in `memory-policy-benchmark/` do not use the Q216D engine.

## What Q216D is

Q216D is a layered state model. One *density* holds 9 *dimensions*, each with two poles (VOID and VECTOR), which gives 18 representations. Dimension 5 is the *mirror*, where the two poles meet. Twelve densities make a *thruster*, and thrusters stack into larger units. The definitions are in [`docs/design/`](docs/design/).

## How to read the results

- Every number in a README comes from a result file in the same folder or from a dated results note. If a number was later corrected, the note says so.
- To recheck the main honesty-rules figures: `cd honesty-rules && python verify_preprint_numbers.py` (standard library only).
- Seed-to-seed variation was large in places (one cell ranged from 69.5% to 81.5% across three seeds), so results from one seed are weak evidence.
- Some guarantees are built into a design. A model that never sees the hint cannot be moved by it. Those cases are labelled "by construction" and are not counted as evidence.
- An independent AI review rechecked the numbers. Its corrections are applied and listed in [`docs/reviews/CORRECTIONS.md`](docs/reviews/CORRECTIONS.md).

## Who did what

- **Nicolas Brian Quiroz** designed Q216D, set the questions, ran the GPU experiments (Google Colab and Kaggle) and made the decisions.
- **Claude (Anthropic)** wrote most of the test code and the results notes under his direction, and ran the CPU experiments.
- **ChatGPT (OpenAI)**, called "Oren" or "Astra" in the notes, proposed the 2×2 design of the honesty-rules study and acted as a reviewer. It audited scoring, proposed controls, and wrote several of the proofs. Files it wrote are marked.

## Data

No third-party dataset is stored here. Two rounds each of `learner-pilots/` read the public Riiid and Eedi education datasets from their original sources, and only aggregate results are kept (see [`DATA.md`](DATA.md)). Everything else uses synthetic data generated by the scripts. The language models (Qwen2.5 and Qwen3 from Alibaba, OLMo-2 from the Allen Institute for AI, Phi-4-mini from Microsoft) are downloaded from Hugging Face under their own licences.

## Licence

Code: MIT ([`LICENSE`](LICENSE)). Text, notes and figures: CC BY 4.0 ([`LICENSE-docs.md`](LICENSE-docs.md)). Some engine files still carry an old header that says "Confidential". That header is out of date: the files are released under the licences above. It was left in place because the studies record the hashes of those files.

## Cite

For the honesty-rules results, cite the preprint: [10.5281/zenodo.25541591](https://doi.org/10.5281/zenodo.25541591). For the memory-policy benchmark, cite [10.5281/zenodo.25638701](https://doi.org/10.5281/zenodo.25638701). For the tests of the architecture, cite the technical report: [10.5281/zenodo.25575706](https://doi.org/10.5281/zenodo.25575706). For the code, cite the archived release you used: version 0.3.0 is [10.5281/zenodo.25638790](https://doi.org/10.5281/zenodo.25638790), version 0.2.0 is [10.5281/zenodo.25588837](https://doi.org/10.5281/zenodo.25588837), and version 0.1.0 is [10.5281/zenodo.25515341](https://doi.org/10.5281/zenodo.25515341). Details are in [`CITATION.cff`](CITATION.cff).

## Contact

Nicolas Brian Quiroz · ORCID [0009-0003-8431-0048](https://orcid.org/0009-0003-8431-0048) · bepframework@nicolasquirozmd.com
