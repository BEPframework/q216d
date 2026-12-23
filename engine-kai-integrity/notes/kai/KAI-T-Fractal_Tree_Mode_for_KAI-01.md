# KAI-T — Fractal Tree Mode for KAI-01

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026*

Code: `kai01_tree.py` (the mode), `kai01_tree_tests.py` (tests). Inner function: KAI-01 generation 2 (`kai01_gen2.py`). Run on two machines with identical results: the Claude cloud workspace (Python 3.13, numpy 2.5) and the Linux VM on Nico's PC (Python 3.10, numpy 2.2.6).

**Status: experimental.** The tree mode is only as strong as its inner function, and KAI-01 is unreviewed. The mode itself follows standard tree-hashing rules (every node input is unambiguous), so it adds no new weakness of its own.

## 1. Idea

The Q216D hierarchy is self-similar: 12 Thrusters make a Rocket, 12 Rockets a Galaxy, then Cluster, Nebula, Universe. KAI-T hashes data the same way. The message is cut into 1,024-byte Thruster chunks, and each node hashes the digests of up to 12 children. This is the one place "fractal" structure is sound in cryptography: a tree whose security reduces to the inner hash.

| Message size (1 KB = 1,024 bytes) | Top node |
|---|---|
| up to 1 KB | Thruster |
| up to 12 KB | Rocket |
| up to 144 KB | Galaxy |
| up to 1,728 KB (about 1.7 MB) | Cluster |
| up to 20,736 KB (about 20 MB) | Nebula |
| up to 248,832 KB (about 243 MB) | Universe |

## 2. Encoding

| Node | Input to F |
|---|---|
| Leaf (Thruster) | `0x00 ‖ chunk` |
| Inner, level L | `0x01 ‖ L ‖ n ‖ d₁ ‖ … ‖ dₙ`, with n = number of children (1–12) |
| Root | `"KAI-T root" ‖ params ‖ total length (8 bytes) ‖ input of the top node` |

F is KAI-01 generation 2 with its own padding domain byte, 0x0B instead of 0x07, so no tree node can equal plain KAI-01 of any message. The root binds the message length and the parameters (chunk size 1,024, fan-out 12). Leaves of equal length are hashed in one batched call, a whole level at once.

## 3. Test results (identical on both machines)

| Test | Result |
|---|---|
| Batched F equals the one-at-a-time reference | Yes, 14 inputs of 0–3,000 bytes |
| **Naive tree trap:** a textbook Merkle tree (no tags) on a 12-chunk message, and on the 384-byte list of its leaf digests | **Same root: a collision** |
| The same trick against KAI-T (message, its digest list, its node input) | Three different roots |
| 10 boundary messages (empty, 1 byte, 1,023/1,024/1,025 bytes, 12 KB ± 1 …) | 10 different roots |
| Tree root never equals plain KAI-01 of the same message | Yes, 4 of 4 |
| Avalanche: one bit flipped in a 13 KB message, 60 trials | 49.6% of root bits change on average (42.2%–55.5%) |
| Inclusion proofs, 151-chunk message (top node a Cluster) | 6 of 6 honest proofs verify; **0 of 100 tampered proofs accepted** (chunk, sibling, position, length, wrong chunk, 20 each) |
| Proof size at depth 3 | 736 bytes (the other children's digests along the path) |
| Edit one chunk of 151 | Root updated with 4 node hashes instead of 167; equals a full recompute |
| Speed, 4 MB (top node a Nebula), cloud workspace | 1 process: 3.1 s for the whole tree (1.4 MB/s); leaves alone 2.9 s on 1 process, 1.45 s on 2 |
| Speed, batching | 288 KB of leaves: 3.0–3.1 s one at a time vs 0.1 s batched |

Test vectors (message = bytes `i mod 251`):

| Length | Top node | Root |
|---|---|---|
| 0 | Thruster | `0ea351fcc64183664ea7dee1b266267aa12bde39dffd27c3551e1a85647ebfe2` |
| 1 | Thruster | `538c974235b13654e1cbe2fca4366ffd66fb2d1fe6d311e882f8d1b0487b5c89` |
| 1,024 | Thruster | `c80a57c2f20141792449c655f9febc1e6e8eabe0e47aaa7e31480aaacd69a51b` |
| 1,025 | Rocket | `c77b9845aef3a2ab417b941b5bc67827a8debdc11171278de0bcf946802fc86a` |
| 12,288 | Rocket | `57b08ba1e6f9ebb38377cdbe8b8c4eba81ae492f879b9157cbf70692853a66d5` |
| 12,289 | Galaxy | `2b0d5a8caaf699c9dda9d6f5d3cde64282cda8b629e438cc2a916bf11c3a35f7` |
| 147,456 | Galaxy | `1117a552c4637b9a809ab92d6aec36a55b186803e64cdcb19701621436007cd3` |
| 147,457 | Cluster | `9648afa4ed66440cfb8c9f6ebec9c88c2b09088b34fd641e7edfff6fe5dd1c6a` |

## 4. What this gives Q216D

- **Parallel hashing that matches the hierarchy:** each Rocket or Galaxy can be hashed on its own core or machine, and the results combine exactly.
- **Proofs for one piece:** anyone holding the root can check a single 1 KB Thruster with a few hundred bytes of proof, without the rest of the data.
- **Cheap updates:** editing one piece costs one path (4 hashes here), not the whole tree.

## 5. Limits

- The speed figures are for the numpy reference. The large gain from batching comes from numpy's per-call overhead, not from cryptography; a C implementation would be much faster in both modes.
- The tree mode does not make KAI-01 stronger. All open items in the KAI-01 and Trail Bounds documents still apply. For anything real, the inner function can be swapped for SHA3-256 or `dual_hash()` without changing the tree.
- Not reviewed by anyone outside this project.
