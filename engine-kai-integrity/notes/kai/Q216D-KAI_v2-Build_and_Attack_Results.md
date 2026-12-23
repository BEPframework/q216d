# Q216D-KAI v2 — Build and Attack Results

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 6, 2026*

Code: `q216d_kai2.py`. Tests: `q216d_kai2_tests.py`. Both need `q216d_fixed.py` and `cryptography` ≥ 45. One run in the Claude workspace, fresh random keys; not yet reproduced on a second machine and not reviewed by a cryptographer.

## 1. Result

KAI v2 does what the KAI design says it should, in a form a stranger can check. Every forgery was refused, signatures verify with the public identity key alone, any single flip event can be proved without revealing the rest of the history, and a stolen device stops reading new data at the next epoch.

On the question "does Q216D make it stronger": the measured answer has three parts.

1. **The helix with fresh input heals exactly as fast as the best conventional ratchet**, not faster.
2. **The helix without fresh input never heals.** A thief who copies the state can follow the trajectory forever. The unpredictable input (HRV in the original design, operating-system randomness here) is what makes the trajectory a key.
3. **The helix layout beats a plain single-key design in two measured ways**: one leaked slot key opened 3 of 500 records instead of all of them, and a thief holding one complete strand opened 0 of 1,500. Both are known techniques (key separation, secret splitting). The helix is the structure that organises them.

## 2. What was found on disk first

Design sources read: `Q216D_Technical_Specification.md`, `Q216D_Manifesto.docx`, `Q216D_Hierarchy_Addendum.docx`, `q216d_kai_complete` (KAI v1 code), `Q216D-State-Bound-Crypto-Prototype.zip` (the author's earlier design files, not included in this repository).

KAI v1 as written, run unchanged:

| KAI v1 test | Result |
|---|---|
| Forged signatures accepted by a verifier holding only the public key | 1,000 / 1,000 |
| Random challenge responses accepted by that verifier | 1,000 / 1,000 |
| Forged signatures accepted by the signer's own engine | 0 / 1,000 |
| Simulated Kyber: receiver recovers sender's secret | 0 / 100 |

Cause: the v1 signature is a keyed hash, so only the key holder can check it, and the Kyber layer is a placeholder.

## 3. How v2 maps the design

| Design claim | v2 mechanism |
|---|---|
| Flip history is the identity (design point 4) | Every pole flip is a salted leaf in a Merkle tree. The root is the public fingerprint of the whole history. |
| Prove knowledge of the trajectory without revealing it; selective disclosure | Any one event is proved with its salt and 12 hashes. Other events stay hidden. This is selective disclosure, not a general zero-knowledge proof. |
| Trajectory is the private key | A living secret absorbs each epoch's flip events plus 32 bytes of fresh entropy. The engine's noise is driven by that secret. |
| Signature anyone can verify | Each epoch's key (Ed25519 and ML-DSA-65, both must verify) is certified by the previous epoch's key, back to the identity key. |
| Double helix | 108 slots. Each slot key needs the VOID strand secret and the VECTOR strand secret. A flip rotates that slot one way. |
| Dimension 5 as the link | Not rebuilt here. Use the hybrid X25519 + ML-KEM-768 wrap in `q216d_crypto.py` v2.1. |

## 4. Attack results

Counts are attacker successes unless the row says otherwise.

| Attack | Result | Secure value |
|---|---:|---|
| Genuine signatures accepted (third party, public key only) | 500 / 500 | all |
| Random signature bytes | 0 / 500 | 0 |
| Valid signature, different message | 0 / 500 | 0 |
| Valid signature relabelled to another epoch | 0 / 500 | 0 |
| Only the Ed25519 half valid / only the ML-DSA half valid | 0 / 500 each | 0 |
| Impostor with the same name: certificates / signatures | 0 / 12, 0 / 100 | 0 |
| Certificate with altered history fingerprint | 0 / 500 | 0 |
| True flip event proved against the fingerprint | 500 / 500 | all |
| Altered event / wrong position / wrong identity accepted | 0 / 500 each | 0 |
| Sealed record: one bit changed / moved to another slot | 0 / 500 each | 0 |
| One strand stolen (VOID only): records opened | 0 / 1,500 | 0 |
| One slot key leaked: records opened | 3 / 500 | about 1 in 108 |
| Device stolen 4 epochs later: older records opened | 0 / 108 | 0 |

**Stolen device (complete copy of every secret):**

| What the thief tries | Result |
|---|---:|
| Sign during the stolen epoch | 100 / 100 accepted |
| Backdate a signature to an earlier epoch | 0 / 500 |
| Present own next-epoch key to a verifier that already has the real one | 0 / 60 accepted; clone proven by conflicting certificates 60 / 60 |
| Present own next-epoch key to a verifier that has not seen the real one | 60 / 60 accepted |
| Use the stolen key after rotation, verifier accepts newest epoch only | 0 / 60 |
| Use the stolen key after rotation, verifier keeps history | 60 / 60 accepted |

**Healing: share of new records the thief can still open, by epochs since the theft.**

| Design | Same epoch | 1 | 2 | 3–4 | 5–8 | 9–16 |
|---|---:|---:|---:|---:|---:|---:|
| Helix, fresh entropy every epoch + flip rotation | 15/15 | 0/32 | 0/32 | 0/64 | 0/128 | 0/257 |
| Conventional single-key ratchet, fresh entropy every epoch | 15/15 | 0/32 | 0/32 | 0/64 | 0/128 | 0/257 |
| Helix, fresh entropy only when a slot flips | 15/15 | 24/32 | 9/32 | 17/64 | 9/128 | 3/257 |
| Helix, no fresh input (deterministic) | 15/15 | 32/32 | 32/32 | 64/64 | 128/128 | 257/257 |

Cost (Python reference): sign 0.89 ms, verify 0.32 ms, engine step with key updates 2.2 ms. Signature 3,421 bytes, public key 1,984 bytes, 42 bytes of overhead per sealed record. History in this run: 4,095 events over 2,304 steps.

## 5. Limits

- A thief is a full impersonator until the next epoch, and remains one toward any verifier that never sees the real certificate. Closing that needs a public or pinned certificate log.
- A verifier that keeps history cannot tell a stolen old key from a genuine old message. Use newest-epoch-only where that matters.
- One-strand protection only holds if the two strands really live on two devices. In this run both sat in one process.
- Flip-driven rotation alone is the weakest schedule tested. Rotation on flips adds per-slot forward secrecy; it should not be the only source of healing.
- Fresh entropy here is `os.urandom`. HRV as the entropy source is untested, and its real entropy rate would have to be measured (NIST SP 800-90B).
- "Five independent hard problems" is not established. v2's signature strength is the stronger of Ed25519 and ML-DSA-65, and its confidentiality is AES-256 and SHA3. Trajectory inversion is not a tested hardness assumption.
- No side-channel, timing or memory-wiping analysis. Python cannot guarantee that old secrets are erased.

## 6. Next steps

1. Decide whether the two strands live on two devices (for example phone and watch). That is where the double helix gives protection a single-key design does not have.
2. Add the certificate log, so a clone is caught by every verifier and not only by those already following.
3. Measure HRV entropy per sample before using it as the fresh input.
4. Fold in rule D and a CRC from the guard experiment as checks on each accepted frame.
5. Reproduce on Kaggle, then put the design in front of a cryptographer before any public claim of strength.

No production cryptosystem, security proof, post-quantum advantage over standardized schemes, or novelty finding is claimed.
