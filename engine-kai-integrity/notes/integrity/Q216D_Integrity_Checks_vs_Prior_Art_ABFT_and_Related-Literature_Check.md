# Q216D Integrity Checks vs Prior Art — Literature Check

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Purpose: place the Q216D fault-detection results (cost study, paired-strand, circle invariant, selective recomputation; see the reproduction docs) against established fault-detection research, before naming or pitching the work. Based on a web literature check on December 14, 2026; this is a scoping survey, not a systematic review.

## 1. The established families, and which Q216D check belongs to each

| Q216D check | Established family | Key prior work |
|---|---|---|
| Circle invariant cos² + sin² = 1; mirror pairs computing the same signal | **Algorithm-based fault tolerance (ABFT):** add redundancy shaped by the algorithm so that cheap invariants hold, and check them | Huang & Abraham, "Algorithm-Based Fault Tolerance for Matrix Operations", IEEE Trans. Computers 33(6):518–528, 1984. Applied to matrix multiply, LU, Cholesky, QR, FFT, CNNs (FT-CNN; NVIDIA ABED for convolutions), transformers (ALBERTA; FT-Transformer) |
| Selective recomputation of cheap lanes; Oren's partial recomputation | **Selective duplication / replication / re-execution:** recompute only the parts that matter most | Pattabiraman et al., DSN 2007 (Selective Replication); Shoestring (ASPLOS 2010); SDSC (KU Leuven); patents on detecting soft errors by selective re-execution and by selective duplication |
| Dynamics rules; motion rule (state must move) | **Program invariants / symptom-based detection:** assertions that honest runs always satisfy | Radish (invariant-based SDC detection, aerospace computing); Shoestring's symptom-based detection |
| Trajectory monitoring against a healthy history | **Model-based fault detection (analytical redundancy):** compare against a model's prediction, test the residual | Kalman-filter innovation monitoring, fault-tolerant control |
| Full recomputation | **Duplication / dual modular redundancy** | EDDI and software instruction duplication; hardware DMR |

## 2. How the Q216D numbers compare (orders of magnitude only)

| Approach | Reported overhead | Coverage reported |
|---|---|---|
| ABFT error detection for convolutions | about 6–23% | high for the faults it targets |
| FT-Transformer, end-to-end attention | 13.9% average | — |
| Selective Replication (DSN 2007) | about 59% less than full duplication | 97% of the data errors that full duplication catches |
| Meta in-fleet testing (not online checking) | — | about 70% of fleet corruptions within 15 days |
| **Q216D selective recomputation** | **about 24% of a recompute** | 100% of tested phase, cosine, generator and frozen faults; 71.6% of random signal faults; 0% of shared-generator faults |

The Q216D figures sit in the same range as published techniques. They are on a different workload (the Q216D engine itself), so they cannot be compared directly.

## 3. Why the problem matters

Silent data corruption from faulty hardware is a documented production problem. Meta reports hundreds of CPUs with real silent data corruption found across its fleet, and Google describes "mercurial cores" that compute wrong results. Recent work extends detection to LLM training and cloud computation validation (Orthrus, SOSP 2025). Cheap online checks are an active, funded area (Meta issued a research call on detection).

## 4. Where novelty could, and could not, come from

- **Not novel as a family.** Each Q216D check is an instance of a known technique: invariants (ABFT, program assertions), selective recomputation, model-based residuals. The trigonometric identity and checksum-style redundancy are textbook.
- **Possibly novel as a design pattern:** *build a computation with dual (VOID/VECTOR) representations on purpose, so that cheap cross-representation invariants always exist, then check those instead of recomputing.* ABFT adds redundancy to an existing algorithm; the Q216D idea would be to design the representations so the redundancy comes for free. That is worth testing, but it is unproven until it works on a computation other than the Q216D engine.

## 5. Recommended next steps

1. **Close the blind spots:** include each density's signed contribution in the snapshot and recompute the thruster aggregate (cheap weighted sum). This catches sign flips and R5 changes.
2. **Outside-workload test:** pick one standard workload (a matrix multiply or a small control loop, such as a tokamak controller step) and compare, at matched overhead, (a) standard ABFT or a selective-duplication baseline, against (b) a Q216D-style dual-representation version of the same computation. Measure coverage, false alarms and cost.
3. **Name it as a hypothesis, not a product,** until step 2 shows an advantage. For example: "dual-representation invariant checking", tested against ABFT.

## Sources

- Huang, K.-H., Abraham, J. A. "Algorithm-Based Fault Tolerance for Matrix Operations." IEEE Transactions on Computers 33(6):518–528, 1984. https://graal.ens-lyon.fr/~abenoit/CR02/papers/abft2.pdf
- Bosilca et al. "Algorithmic Based Fault Tolerance Applied to High Performance Computing." 2009. https://arxiv.org/pdf/0806.3121
- Kosaian & Vinayak. "Arithmetic-Intensity-Guided Fault Tolerance for Neural Network Inference on GPUs." SC21. https://www.pdl.cmu.edu/ftp/slides/2021/Kosaian-SC21.pdf
- Zhao et al. "FT-CNN: Algorithm-Based Fault Tolerance for Convolutional Neural Networks." https://arxiv.org/pdf/2003.12203
- Hari et al. (NVIDIA). "Making Convolutions Resilient via Algorithm-Based Error Detection Techniques." https://arxiv.org/pdf/2006.04984
- "ALBERTA: ALgorithm-Based Error Resilience in Transformer Architectures." https://arxiv.org/pdf/2310.03841
- "FT-Transformer: Resilient and Reliable Transformer with End-to-End Fault Tolerant Attention." https://arxiv.org/html/2504.02211v2
- Pattabiraman et al. Selective Replication, DSN 2007. https://blogs.ubc.ca/karthik/files/2009/11/DSN07-camera-ready.pdf
- Feng et al. "Shoestring." ASPLOS 2010. https://www-new.llvm.org/pubs/2010-03-ASPLOS-Shoestring.pdf
- Thati et al. "Selective Duplication and Selective Comparison for Data Flow Error Detection." https://lirias.kuleuven.be/retrieve/548157
- Ma et al. "Detecting Silent Data Corruptions in Aerospace-Based Computing Using Program Invariants" (Radish). https://core.ac.uk/download/205041628.pdf
- US patents 8090996 / 8402310, "Detecting soft errors via selective re-execution"; US 8271831, "Tolerating soft errors by selective duplication."
- Dixit et al. (Meta). "Silent Data Corruptions at Scale" (https://arxiv.org/pdf/2102.11245) and "Detecting silent data corruptions in the wild" (https://arxiv.org/pdf/2203.08989).
- Hochschild et al. (Google). "Cores that don't count." HotOS 2021. https://www.gwern.net/doc/cs/hardware/2021-hochschild.pdf
- Liu et al. "Orthrus: Efficient and Timely Detection of Silent User Data Corruption in the Cloud." SOSP 2025. https://web.cs.ucla.edu/~harryxu/papers/orthrus-sosp25.pdf
