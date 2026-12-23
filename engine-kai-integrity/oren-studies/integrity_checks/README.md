# Q216D transition checks at fixed checksum widths

Research record for Nicolas B. Quiroz, MD | December 14, 2026

The rules caught many faulty transitions when an independently trusted prior state was available. A second execution with a 16-bit CRC matched or exceeded the rules on all tested computation scenarios. Neither could detect a wrong seed shared by both paths. The 70.8% figure from the other experiment remains unverified because its exact harness and fault distribution were unavailable.

## Detected changes in the 108-bit projection

| Scenario | Changed | Producer CRC or residue | CRC plus Q216D rules | Second run CRC 8 / 16 / 32 | Second run prime 8 / 16 / 32 |
|---|---:|---:|---:|---:|---:|
| Noise disabled | 1095 | 0 | 1087 | 1091 / 1095 / 1095 | 1094 / 1095 / 1095 |
| Wrong starting seed | 1108 | 0 | 1103 | 1101 / 1108 / 1108 | 1106 / 1108 / 1108 |
| Wrong ordinary pole | 1200 | 0 | 687 | 1200 / 1200 / 1200 | 1200 / 1200 / 1200 |
| Previous output | 851 | 0 | 75 | 851 / 851 / 851 | 845 / 851 / 851 |
| Dimension 5 cycle | 636 | 0 | 636 | 636 / 636 / 636 | 636 / 636 / 636 |
| Both paths use wrong seed | 1108 | 0 | 0 | 0 / 0 / 0 | 0 / 0 / 0 |

Each row has 1,200 attempts. Only changes visible in the named encoding enter the denominator. The 108-bit projection hides 564 observer cycles and 31 stale differences. The first exploratory run used a different random stream and hid 569 observer cycles. All tables here use the final run. No clean alarms occurred on the 1,200 frames. Repeated frames from eight trajectories are correlated. These are counts for specified faults and do not estimate field rates.

## Storage faults and diagnostic controls

All three CRC widths flagged every sampled one-bit flip and contiguous burst of 1 to 32 inverted bits. For deliberately CRC-preserving changes the CRC alone must miss. Adding the rules caught 1,177 / 1,173 / 1,200 out of 1,200 at 8 / 16 / 32 bits. The ordinary prime residue caught 1,094 / 1,200 / 1,200. For deliberately residue-preserving changes the residue must miss. CRC alone caught 1,113 / 1,200 / 1,200. These targeted examples depend on the width and do not provide a general ranking. CRC uses zero initialization, no reflection or final XOR, and generator low terms 07, 1021 and 04C11DB7 in hex. Prime moduli are 251, 65521 and 4294967291.

## What the comparison controls

The local Q216D-KAI-v3 fixed-point engine generated eight 150-step traces with default settings and zero boost. Test.py uses seeds 1900–1907 and alternate seeds 9900–9907. Noise disabled changes the calculation inside a duplicate engine. Ordinary pole flips, observer cycles and stale substitutions occur before the producer generates its checksum. This explains why a checksum computed from the faulty result alone always agrees. A separate run of the same code with trusted inputs supplies the reference checksums. This models redundant execution and cannot establish protection against a shared software defect. In the shared-seed condition both checks use the same alternate trajectory, with no independent correct seed available to the detector.

I implemented two rules from the engine. One independently predicts the observer from previous pressure sums and the prior observer label. The other rejects pole changes when prior stability minus the maximum possible one-step drain and adverse noise still meets the flip threshold. These are necessary conditions. A plausible but incorrect transition can pass. In the noise-disabled case the stability rule alone already caught 1,087, so adding Dimension 5 produced no extra detections there. It alone caught the visible observer cycles and the 75 visible stale cases.

Widths match only the CRC and residue fields. The rules also read trusted prior poles, observer labels and fixed-point stabilities. The second execution needs engine state and computation. Neither additional resource is free. Total memory, wall time per method, protected history and hardware independence were not matched. These results do not establish a cost advantage, encryption strength or novelty.

## Preserving the observer

The older 108-bit adapter is binary. The v3 engine exposes 96 binary poles and 12 ternary labels. My experimental 108-bit projection maps VECTOR to one and folds MIRROR into VOID. It is not an existing adapter bug. An unrestricted snapshot has 2^96 × 3^12 possibilities, requiring 116 bits at fixed width. The included codec stores the 12 trits as 20 bits above 96 pole bits, serialized in 15 bytes. The simpler 120-bit layout also uses 15 bytes. Neither includes stability, time or RNG state. Use a distinct format version for any integration.

The 116-bit version exposed all 1,200 observer cycles and detected 201 of 882 changed stale outputs with the rules. The codec round-tripped every one of 531,441 observer combinations paired with a rotating one-hot pole and rejected four malformed buffers. It did not enumerate all binary pole combinations.

## Log scope and reproduction

Static review of q216d_kai3.py shows that Verifier3.sync checks a signed head against its stored head and length. CertLog tracks certificate epochs and revocations in memory. Verifier3.verify checks signatures and epoch policy without recording individual message consumption. A synchronized certificate epoch alone cannot distinguish a repeated valid operation within that epoch. The log was not executed in this study.

Run `python test.py` and `python codec.py` from this directory using Python 3.11+ with assertions enabled. The included q216d_fixed.py is the original local engine copy. In results.csv the first columns specify encoding width, checksum width, scenario, attempts and visible changes. Remaining columns count alarms. The shadow columns use the second execution. Clean rows count false alarms. The exact comparison is a reference outside the checksum budget.
