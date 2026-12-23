# Engine, KAI and integrity studies

Three related lines of work that share one code folder, because the scripts import each other.

> **Experimental research code. Independent security review is pending. This release makes no claim of stronger encryption or quantum resistance. Do not use it to protect real data.** This covers KAI v2, KAI v3, KAI-01 and KAI-T. Where a hash is needed, `dual_hash()` wraps KAI-01 with SHA3-256 so the result is never weaker than SHA3-256.

## 1. The fixed-point engine

`q216d_fixed.py` is an integer-arithmetic (Q32 fixed-point) port of the Q216D engine. The same seed gave identical fingerprints on every machine tried (`results/engine_fingerprints_2026-12-22.txt`). Notes in `notes/engine/` cover the port, the mirror bridge, the trajectory hash, a noise-filter test and a long-run measurement of how much the engine's output keeps varying.

## 2. KAI: experimental cryptography on the engine

| Item | Finding |
|---|---|
| Guard experiment | Against a network attacker, a Q216D guard added nothing to a complete authenticated-encryption baseline. Inside the trusted boundary it caught a computation fault the baseline could not see. |
| KAI v2 | Every forgery was refused. On "does Q216D make it stronger": the helix with fresh input heals exactly as fast as the best conventional ratchet, not faster, and without fresh input it never heals. Its two measured gains (key separation, secret splitting) are known techniques that the helix organises. |
| KAI v3 | Closes most v2 limits in software (two-device signing, public certificate log, recovery key). "No cryptographer's review" stays open. |
| KAI-01 | A sponge hash on the 2,592-bit rocket state. Generation 2 has a proven minimum 2-round differential and linear trail weight of 16. Bounds for 3 or more rounds are unfinished, and there has been no outside cryptanalysis. |
| KAI-T | A tree-hashing mode that follows the Q216D hierarchy. It adds no weakness of its own and no strength either. |
| Toy isogeny-graph hash | A small-prime teaching example (CGL hash), not a usable construction. |

## 3. Integrity (fault-detection) studies

Checks that detect a corrupted computation step without recomputing everything: paired strands, a circle invariant (cos² + sin² = 1), selective recomputation, and model-based monitors on a toy control loop. Most were written by the second AI reviewer and reproduced here.

- The checks work, and each is an instance of a known family: algorithm-based fault tolerance (Huang and Abraham, 1984), selective recomputation and model-based residuals. See `notes/integrity/Q216D_Integrity_Checks_vs_Prior_Art_ABFT_and_Related-Literature_Check.md`.
- On the control benchmark, the mirror monitor sat on the same trade-off curve as ordinary filters. A one-line blend with one ordinary filter matched it at a fraction of the cost (about 3 µs against 40 to 60 µs), and mirror pairing showed no advantage over shuffled pairing.
- A pulse-memory test failed its pre-set pass rule. At the main timing, the standard Q216D pairing decoded a past pulse 54.6% of the time, against 53.6% with switching off, 54.1% with an alternative pairing and 52.8% with a plain reset. The rule required a 2-point lead over every comparator.
- Restoration, not pole switching, drives the engine's sustained variation: with restoration off, the median 500-step range fell from about 0.87 to about 0.33; switching off barely changed it.
- A connected controller built from the paired-filter idea worked mechanically but showed no meaningful advantage over a matched simple filter (median tracking-error ratio 0.999; better in 23 of 40 settings). It is not a validated tokamak controller.

## Folder contents

- `code/`: all scripts in one folder so that imports resolve. Run from inside the folder, for example `python q216d_kai3_tests.py`. The KAI scripts need the `cryptography` package (version 45 or later); the KAI-01 trail-bound scripts need a SAT solver as described in their headers.
- `results/`: saved result files, including reruns of the KAI-01 tests.
- `notes/engine/`, `notes/kai/`, `notes/integrity/`: dated results notes.

## 4. Oren's studies (`oren-studies/`)

The second reviewer's own reports, scripts and result files:

| Folder | Contents |
|---|---|
| `integrity_checks/` | Paired-strand, circle, selective-recomputation, matrix and FFT checks, with the engine version they used |
| `mirror_counting_and_reuse/` | Mirror-pair counting result and the signal-reuse timing test |
| `restoration_and_switching/` | Which mechanism drives the engine's variation |
| `pulse_memory/` | The one-density pulse memory test (failed its pre-set rule) |
| `connected_controller/` | The controller comparison |
| `archives/` | The original study packages, unpacked, as they were delivered |

Three very large trace files (about 10 MB and 60 MB) are left out: the pulse-memory state arrays and the controller traces. Their summaries are included.

The engine in `oren-studies/` is the version those studies used (SHA-256 `b9c88e07…`). The copy in `code/q216d_fixed.py` is the later version used by the KAI and integrity scripts. Do not edit either file: several scripts check its hash. The engine files keep their original header text for that reason.
