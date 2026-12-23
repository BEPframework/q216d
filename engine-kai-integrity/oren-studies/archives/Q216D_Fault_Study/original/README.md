# Q216D state-bound cryptography prototype

Prepared for Nicolas B. Quiroz, MD. Research implementation, September 2026.

## Outcome

Implemented a working encryption adapter for the clarified Q216D switch layout: 12 densities, nine complementary binary pairs per density, 108 bits and 216 representation slots per thruster. Twelve thrusters form a Rocket; 144 a Universe; 1,728 a Galaxy; 20,736 a Nebulae.

All 1,507 functional/negative assertions passed in the recorded run. This is not 1,507 cryptanalytic attacks or independent security proofs.

## Design

One bit selects exactly one pole per pair: 0 selects VOID-R(d+1), 1 selects VECTOR-R(9-d), with zero-based dimension d. Density-major bit index is density*9+dimension. R5/R5 keeps two distinct pole labels even though the representation number is identical. This implementation does not enforce additional middle-pair dynamics or restrictions on reachable states.

State encoding is a version prefix, four-byte big-endian thruster count, then each 108-bit value in fourteen big-endian bytes (top four bits zero). Ordered positions identify thrusters. Reordering them changes context. Explicit stable IDs and a graph are not represented.

A fresh master secret is 32 bytes from the operating system random generator. Never derive it from Math.random(), passwords, a short world seed, or displayed states. The public state is SHA-256 hashed and used as HKDF-SHA256 salt. A versioned, length-delimited application context supplies HKDF info. The resulting 32-byte key encrypts via AES-256-GCM with a random 12-byte nonce and version/context as associated data. Envelope = nonce || ciphertext || 16-byte tag.

References: [HKDF, RFC 5869](https://www.rfc-editor.org/rfc/rfc5869); [cryptography AEAD documentation](https://cryptography.io/en/latest/hazmat/primitives/aead/).

## Threat model and limits

An outsider may know all state bits and application context and may alter the encrypted envelope. The master secret remains private. The adapter's confidentiality/authentication rests on the standard primitives and correct key/nonce handling, not on Q216D's combinatorial size. No claim is made of an advantage over using ordinary context identifiers with the same cryptography.

The test suite independently randomizes all thruster snapshots through secrets.randbits instead of expanding a million-choice seed. These are synthetic snapshots. It does not execute either supplied HTML, the waveform generators, density-frequency dynamics, coupling, or state transitions. Snapshot binding is a first integration boundary, not a cryptographic validation of the full engine.

Adding thrusters increases the size of context bound to a key, not the output key length or nominal security level. This prototype does not answer whether Q216D could itself become a competitive hash or pseudorandom generator. That research requires a separate, fully specified bit-level transition/output function and cryptanalysis.

State is public context, not an authentication credential. Anyone holding the master secret can create valid envelopes for any state. Master-key compromise is not contained by adding thrusters. No forward secrecy, state-recovery resistance of the engine, access-control service, replay protection, durable key storage, zeroization, multiplayer synchronization, or full game-state integrity is implemented. The same switch pattern can recur; callers must bind an application session and checkpoint identifier if that distinction matters. Floats, pending events, timing and topology are absent from this switch-only snapshot.

Decryptors must retain the exact state and context separately. Losing either or the master secret prevents recovery. Random 96-bit nonces have a nonzero birthday collision probability; high-volume deployment needs an explicit per-key usage limit, rotation and crash/concurrency-safe nonce strategy. Do not deploy this research adapter for real secrets without engineering review. Temporary test secrets are generated in memory and not included in the package.

## Recorded tests

- Encrypt/decrypt round trip and deterministic derivation for matching inputs.
- Fresh encryption produced a different envelope in the two-call check (not proof of nonce uniqueness).
- Wrong master and wrong context rejected.
- One-bit mutation in each of 82 envelope bytes rejected for the example message.
- Each of the 1,296 Rocket switch bits changed individually; all mismatched decryptions rejected.
- All 108 pair positions checked for complementary representation mapping.
- Invalid states, truncated envelopes, node order and node count changes rejected.
- Round trips at 1, 12, 144, 1,728 and 20,736 thrusters.
- R5/R5 pole labels preserved distinctly in encoding.

Detailed counts and single-run local timing measurements are in results.json. Timing excludes state generation and is not a throughput benchmark. Tests use fresh random cryptographic material, so rerun timings and ciphertexts vary. No original user files were modified.

## Reproduction

Requires Python 3 and cryptography (tested with 46.0.0). From this directory run:

```sh
python3 test_prototype.py
```

Complete source is q216d_crypto.py. The harness writes results.json.

## Next engineering decision

For an application feature, the concrete use is state-bound encrypted checkpoints or replay payloads. Compare this against standard AEAD with the same state included directly as associated data; the latter may be simpler and equally sufficient. For a new cryptographic primitive, first define a different candidate specification with secret state, exact integer arithmetic, update order, cross-thruster mixing and output extraction. Neither a standard-crypto adapter nor a large state count establishes that new primitive.
