# Q216D-KAI v3 — Closing the v2 Limits

*Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 6, 2026*

Code: `q216d_kai3.py`. Tests: `q216d_kai3_tests.py`. Needs `q216d_fixed.py`, `q216d_kai2.py`, `cryptography` ≥ 45. Run on two machines (Claude cloud workspace; Linux VM on the author's Windows PC, x86-64, Python 3.10) with identical attack counts and an identical test vector:

`6f2ff113923e1913f4708e4b8978c9ee88015d6c77665f4e7f56bbc185014497`

## 1. Status of each v2 limit

| v2 limit | v3 change | Status |
|---|---|---|
| A thief can impersonate until the next epoch, and indefinitely to anyone who never sees the real certificate | Signatures and rotations need both devices; certificates count only if they are in a public append-only log; an offline recovery key can revoke | One stolen device: no impersonation at all. Both stolen: limited to one epoch, or detected at the owner's next rotation and revoked. "Indefinitely" is closed. |
| One-strand protection only counts on two devices | The VECTOR strand runs as a separate operating-system process; only messages cross a pipe | Closed in software. Two physical devices and an encrypted link are still to do. |
| HRV entropy untested | Min-entropy measured on real heartbeat records; a combiner that hashes OS randomness with heartbeats; guessing attack run | Measured and usable with a conservative credit. Not a full SP 800-90B assessment. |
| One run, one machine | Deterministic test vector; full suite rerun on a second machine | Closed. |
| No cryptographer's review | Security statements written out (Section 4) | Not closed. Only a reviewer can close it. |
| "Five hard problems" not established | Replaced by a tested statement of what an attacker must do (Section 5) | Restated. Trajectory inversion is still not an established hard problem, and v3 does not rely on it. |

## 2. Attack results

Counts are attacker successes unless the row says "detections" or "accepted (genuine)".

| Situation | Attack | Result |
|---|---|---:|
| No theft | Genuine co-signed signatures accepted by a third party | 200 / 200 |
| | Random bytes; different message; only one device's half valid; one device's signature in both halves | 0 / 200 each |
| One device stolen (full memory image) | Thief signs alone | 0 / 200 |
| | Thief rotates to a key pair of his own | 0 / 80 |
| | Thief opens sealed records (4 guesses each) | 0 / 800 |
| One device stolen and the thief can reach the other | Thief's first request answered | 15 / 15 |
| | Fork detected, device locked at the owner's next request (detections) | 15 / 15 |
| | Thief's requests answered after the lock | 0 / 15 |
| Both devices stolen | Thief signs during the stolen epoch | 20 / 20 |
| | Owner rotates first: thief's key accepted by a brand-new verifier | 0 / 20 |
| | Owner rotates first: stolen old key, verifier accepts newest epoch only | 0 / 20 |
| | Owner rotates first: stolen old key, verifier keeps history | 20 / 20 |
| | Thief rotates first: his key accepted until the owner notices | 10 / 10 |
| | Thief rotates first: owner alarmed at own next rotation (detections) | 10 / 10 |
| | Thief rotates first: thief accepted after recovery-key revocation | 0 / 10 |
| | New records opened in the theft epoch / after the next rotation | 31 / 31, then 0 / 161 |
| Certificate log | Entry altered without re-chaining, new verifier accepts | 0 / 50 |
| | Operator rewrites and re-signs history, existing verifier accepts | 0 / 50 |
| | Keyless attacker squats the next epoch | 0 / 100 |

Cost (Python reference): signing 7.5 ms, verifying 0.66 ms, signature 6,794 bytes, identity public key 3,968 bytes.

## 3. Heartbeat entropy

Data: MIT-BIH Arrhythmia Database records 100 and 101 (raw beat annotations, 360 Hz), and 23 interpolated 4 Hz series from the HRV stress dataset on disk. Estimator: best of six online predictors, 99% upper bound on its hit rate, in the manner of SP 800-90B prediction estimators.

| Source | Samples | Min-entropy per beat |
|---|---:|---:|
| Record 100, 2.8 ms resolution | 2,271 | 4.33 bits |
| Record 100, 8.3 ms resolution | 2,271 | 2.92 bits |
| Record 101, 2.8 ms resolution | 1,863 | 4.70 bits |
| Record 101, 8.3 ms resolution | 1,863 | 3.32 bits |
| 23 interpolated series, 1 value per second, 8 ms bins | 176,100 | 2.81 – 4.37 bits (median 3.61) |

Credit used: 1.5 bits per beat, half the lowest raw-beat figure at wearable-grade resolution. That gives 171 beats for 256 bits, about two to three minutes of heartbeats.

Guessing attack: an attacker with 65,536 guesses per epoch, using the other record as his model, recovered the heartbeat input in 97.8% of epochs with 1 beat per epoch, 77.9% with 4 beats, 2.8% with 6, and 0 of 515 with 8 or more.

Combiner test, OS randomness forced to a constant on both devices: without heartbeats a thief of both devices opened 129 of 129 new records after rotation. With 171 heartbeats per epoch on one device he opened 0 of 129.

## 4. Security statements

Sketches by reduction to standard assumptions. They are not machine-checked and have not been reviewed.

**Proposition 1 (signatures, no theft).** A verifier accepts a signature only if four signatures verify: Ed25519 and ML-DSA-65 from each device. An attacker without keys who produces an accepted signature on a new message has forged an Ed25519 signature and an ML-DSA-65 signature. Forgery is therefore at least as hard as the harder of the two schemes.

**Proposition 2 (one device stolen).** With the complete state of one device, an accepted signature or certificate still requires the other device's Ed25519 and ML-DSA-65 signatures, so Proposition 1 applies to that device. A slot key is HKDF of two contributions. One is unknown and derived from a 256-bit secret, so the key is indistinguishable from random if HKDF-SHA3-256 is a pseudorandom function.

**Proposition 3 (history binding).** Leaves and nodes are hashed with different prefixes and the event count is signed. Two different histories with the same fingerprint and count give a SHA3-256 collision.

**Proposition 4 (selective disclosure).** Each leaf is the hash of a salt and an event, and salts are HMAC outputs under a secret key. Disclosing some events reveals nothing about the others beyond their number, in the random-oracle model.

**Proposition 5 (healing).** Suppose a thief holds all secrets at some time, and at the next epoch boundary a device mixes in an input with min-entropy k that the thief does not see. Then every later secret of that device, and every later slot key, can be distinguished from random only by guessing the input, with advantage at most q / 2^k for q guesses, in the random-oracle model. With no such input, k = 0 and nothing heals. Both cases were observed (0 / 161 and 129 / 129).

**Proposition 6 (forward secrecy).** Slot secrets advance by HKDF with the old value as key and the old value is discarded. Recovering an earlier slot key from a later state inverts HKDF.

**Proposition 7 (log).** A verifier that has accepted a signed head never accepts a log that changes an earlier entry without a SHA3-256 collision. A log operator who shows two verifiers different histories has signed two different heads of the same size, which is transferable evidence.

## 5. What an attacker must do

To impersonate the identity or read new slot data, an attacker must do one of:

1. Forge both an Ed25519 and an ML-DSA-65 signature, for both devices.
2. Take a memory image of both devices, and then act within the same epoch, or get a certificate into the log before the owner's next rotation and stay undetected only until that rotation.
3. Take one device and also reach the other, and then finish before the owner's next request locks it.

In every case he must also not lose to the entropy the devices mix in at the next rotation. These are five separate barriers in practice (two signature schemes, two devices, the log, fresh entropy, the hash and cipher), but they are not five independent mathematical hard problems, and the document should not call them that.

## 6. Remaining limits

- Two processes on one computer are not two physical devices. A real pairing needs an authenticated, encrypted link, and the second device should ask for the owner's confirmation before answering.
- The log here is an object in memory. A real one is a server with independent witnesses comparing heads.
- A thief who holds one device and can reach the other gets one request answered before the owner's next action. A thief who holds both has one epoch.
- A verifier that keeps history cannot tell a stolen old key from a genuine old message.
- Heartbeat figures come from two 30-minute clinical records and one interpolated dataset, with simple predictors. Someone close to the body can measure a pulse. A full SP 800-90B assessment needs about a million raw samples from the actual sensor.
- Entries are serialized with Python pickle for testing. A deployed format needs a canonical encoding.
- No side-channel analysis. Python cannot guarantee erasure of old secrets.
- No external cryptographic review.

No production cryptosystem, security proof, post-quantum advantage over standardized schemes, or novelty finding is claimed.
