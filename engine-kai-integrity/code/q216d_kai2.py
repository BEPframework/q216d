"""
q216d_kai2.py — Q216D-KAI v2: the trajectory as a living key, built so it can be checked
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

Rebuilds the KAI design (the author's earlier design files) so that each claim
is carried by a mechanism a stranger can verify:

  Flip history as identity      every pole flip is a salted leaf in a Merkle tree; the root is the
                                public fingerprint of the whole history; any single event can be
                                proved without revealing the others
  Trajectory as private key     a living secret S absorbs each epoch's flip events plus fresh
                                entropy (os.urandom by default; an HRV sample can be plugged in);
                                the engine's noise is driven by S, so the path is the key's
  Public verification           each epoch's signing key (Ed25519 + ML-DSA-65, both must verify) is
                                derived from S and certified by the previous epoch's key, back to the
                                identity key. Anyone holding only the identity key can verify.
  Double helix key layout       108 slots (12 densities x 9 dimensions). Each slot key needs BOTH
                                strands (VOID strand secret + VECTOR strand secret). A flip rotates
                                that slot one-way; old generations are gone       (forward secrecy)

Security rests on SHA3-256, HKDF, HMAC, AES-256-GCM-SIV, Ed25519 and ML-DSA-65. Q216D supplies the
structure and the schedule. Requires q216d_fixed.py and cryptography >= 45 (ML-DSA).
Thruster links (dimension 5) use the hybrid X25519 + ML-KEM-768 wrap in q216d_crypto.py v2.1.
"""
from __future__ import annotations

import hashlib, hmac, os, struct
from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ed25519, mldsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCMSIV
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import q216d_fixed as QF

VERSION = b"Q216D-KAI-v2"
SLOTS = [(k, d) for k in range(12) for d in range(9)]
EVENT = struct.Struct(">QQBBBBq")          # index, step, density, dimension, from, to, stability
HDR = struct.Struct(">BBQI")               # density, dimension, generation, epoch


class KAIError(Exception):
    """Verification failed: bad signature, bad certificate, wrong slot, stale generation, tampering."""


def _lab(parts) -> bytes:
    out = bytearray(VERSION)
    for p in parts:
        b = p if isinstance(p, (bytes, bytearray)) else str(p).encode()
        out += struct.pack(">I", len(b)) + b
    return bytes(out)


def hkdf(key: bytes, *parts) -> bytes:
    return HKDF(algorithm=hashes.SHA3_256(), length=32, salt=VERSION, info=_lab(parts)).derive(key)


def H(*parts) -> bytes:
    return hashlib.sha3_256(_lab(parts)).digest()


# ------------------------------------------------------------------ Merkle tree (RFC 6962 shape)
def _node(l: bytes, r: bytes) -> bytes:
    return hashlib.sha3_256(b"\x01" + l + r).digest()


def _split(n: int) -> int:
    k = 1
    while k * 2 < n: k *= 2
    return k


def merkle_root(leaves: list) -> bytes:
    n = len(leaves)
    if n == 0: return hashlib.sha3_256(b"").digest()
    if n == 1: return leaves[0]
    k = _split(n)
    return _node(merkle_root(leaves[:k]), merkle_root(leaves[k:]))


def merkle_proof(leaves: list, i: int) -> list:
    n = len(leaves)
    if n == 1: return []
    k = _split(n)
    if i < k: return merkle_proof(leaves[:k], i) + [merkle_root(leaves[k:])]
    return merkle_proof(leaves[k:], i - k) + [merkle_root(leaves[:k])]


def _root_from(n: int, i: int, h: bytes, proof: list) -> bytes:
    if n == 1:
        if proof: raise KAIError("proof too long")
        return h
    if not proof: raise KAIError("proof too short")
    k = _split(n)
    if i < k: return _node(_root_from(k, i, h, proof[:-1]), proof[-1])
    return _node(proof[-1], _root_from(n - k, i - k, h, proof[:-1]))


def leaf_hash(salt: bytes, event: bytes) -> bytes:
    return hashlib.sha3_256(b"\x00" + salt + event).digest()


def verify_disclosure(root: bytes, n: int, i: int, event: bytes, salt: bytes, proof: list) -> bool:
    """Check that `event` is entry i of the n-event history whose fingerprint is `root`."""
    try:
        return 0 <= i < n and hmac.compare_digest(_root_from(n, i, leaf_hash(salt, event), list(proof)), root)
    except KAIError:
        return False


# ------------------------------------------------------------------ keys, certificates, signatures
def _sig_keys(S: bytes):
    return (ed25519.Ed25519PrivateKey.from_private_bytes(hkdf(S, "sig-ed25519")),
            mldsa.MLDSA65PrivateKey.from_seed_bytes(hkdf(S, "sig-mldsa65")))


def _pub(keys) -> tuple:
    return keys[0].public_key().public_bytes_raw(), keys[1].public_key().public_bytes_raw()


def _sign2(keys, body: bytes) -> tuple:
    return keys[0].sign(body), keys[1].sign(body)


def _verify2(pub: tuple, sigs: tuple, body: bytes) -> bool:
    """Hybrid rule: BOTH signatures must verify, so a break of either algorithm alone is not enough."""
    try:
        ed25519.Ed25519PublicKey.from_public_bytes(pub[0]).verify(sigs[0], body)
        mldsa.MLDSA65PublicKey.from_public_bytes(pub[1]).verify(sigs[1], body)
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


@dataclass(frozen=True)
class Cert:
    """Epoch e's public key and history fingerprint, signed by epoch e-1's key."""
    identity: str
    epoch: int
    pub: tuple
    root: bytes
    n_events: int
    sigs: tuple

    def body(self) -> bytes:
        return _lab(["cert", self.identity, self.epoch, self.pub[0], self.pub[1], self.root, self.n_events])


@dataclass(frozen=True)
class Signature:
    epoch: int
    root: bytes
    n_events: int
    sigs: tuple

    def body(self, identity: str, message: bytes) -> bytes:
        return _lab(["sig", identity, self.epoch, self.root, self.n_events, hashlib.sha3_256(message).digest()])


# ------------------------------------------------------------------ one strand of the helix
class Strand:
    """One helix (VOID or VECTOR): 108 slot secrets plus an entropy pool. A slot key needs both strands,
    so the two strands can live on two devices and neither alone opens anything."""

    def __init__(self, name: str, secret: bytes | None = None):
        root = secret or os.urandom(32)
        self.name = name
        self.slot = {s: hkdf(root, "slot", name, s[0], s[1]) for s in SLOTS}
        self.pool = hkdf(root, "pool", name)

    def on_flip(self, slot, event_digest: bytes) -> None:
        self.slot[slot] = hkdf(self.slot[slot], "flip", event_digest, self.pool)   # one-way, mixes the pool

    def on_epoch(self, fresh: bytes, heal: str) -> None:
        self.pool = hkdf(self.pool, "pool", fresh)
        if heal == "epoch":
            for s in SLOTS: self.slot[s] = hkdf(self.slot[s], "epoch", self.pool)


# ------------------------------------------------------------------ the living key
class KAI2:
    """heal='epoch': every slot absorbs fresh entropy at each epoch boundary and rotates on its own flips.
       heal='flip' : a slot absorbs fresh entropy only when it flips."""

    def __init__(self, identity: str, master: bytes | None = None, epoch_len: int = 32, heal: str = "epoch",
                 entropy=os.urandom, void: Strand | None = None, vector: Strand | None = None):
        master = master or os.urandom(32)
        if len(master) < 32: raise ValueError("master secret must be at least 32 random bytes")
        self.identity, self.epoch_len, self.heal, self.entropy = identity, epoch_len, heal, entropy
        self.S = hkdf(master, "living", identity)
        self._log_key = hkdf(master, "log-salts", identity)
        self.void, self.vector = void or Strand("void"), vector or Strand("vector")
        self.gen = {s: 0 for s in SLOTS}
        self.epoch = self.step_n = 0
        self.events, self.leaves, self.certs = [], [], []
        self._epoch_hash = hashlib.sha3_256()
        self.th = QF.Thruster(QF.seed_from_bytes(hkdf(self.S, "engine")), engine="v3")
        self._prev = self._trits()
        self._keys = _sig_keys(self.S)
        self.identity_pub = _pub(self._keys)
        self._root_cache = (0, merkle_root([]))

    def _trits(self):
        return [(dm.trit(), dm.stab) for D in self.th.densities for dm in D.dims]

    def root(self) -> bytes:
        if self._root_cache[0] != len(self.leaves):
            self._root_cache = (len(self.leaves), merkle_root(self.leaves))
        return self._root_cache[1]

    def step(self) -> None:
        self.th.update(); self.step_n += 1
        cur = self._trits()
        for j, ((a, _), (b, stab)) in enumerate(zip(self._prev, cur)):
            if a == b: continue
            slot = (j // 9, j % 9)
            ev = EVENT.pack(len(self.events), self.step_n, slot[0], slot[1], a, b, stab)
            salt = hmac.new(self._log_key, struct.pack(">Q", len(self.events)), hashlib.sha3_256).digest()
            self.events.append(ev); self.leaves.append(leaf_hash(salt, ev)); self._epoch_hash.update(ev)
            digest = hashlib.sha3_256(ev).digest()
            self.void.on_flip(slot, digest); self.vector.on_flip(slot, digest); self.gen[slot] += 1
        self._prev = cur
        if self.step_n % self.epoch_len == 0: self._next_epoch()

    def _next_epoch(self) -> None:
        new_S = hkdf(self.S, "epoch", self._epoch_hash.digest(), self.entropy(32))
        new_keys = _sig_keys(new_S)
        unsigned = Cert(self.identity, self.epoch + 1, _pub(new_keys), self.root(), len(self.leaves), ())
        self.certs.append(Cert(unsigned.identity, unsigned.epoch, unsigned.pub, unsigned.root, unsigned.n_events,
                               _sign2(self._keys, unsigned.body())))
        self.S, self._keys, self.epoch = new_S, new_keys, self.epoch + 1      # old secret and keys dropped
        self._epoch_hash = hashlib.sha3_256()
        self.th.rng.s = QF.seed_from_bytes(hkdf(self.S, "engine"))            # the path is driven by the key
        self.void.on_epoch(self.entropy(32), self.heal); self.vector.on_epoch(self.entropy(32), self.heal)

    # -- signatures
    def sign(self, message: bytes) -> Signature:
        s = Signature(self.epoch, self.root(), len(self.leaves), ())
        return Signature(s.epoch, s.root, s.n_events, _sign2(self._keys, s.body(self.identity, message)))

    # -- selective disclosure of history
    def disclose(self, i: int):
        salt = hmac.new(self._log_key, struct.pack(">Q", i), hashlib.sha3_256).digest()
        return self.events[i], salt, len(self.leaves), merkle_proof(self.leaves, i)

    # -- slot sealing
    def slot_key(self, slot, gen: int | None = None) -> bytes:
        return hkdf(self.void.slot[slot] + self.vector.slot[slot], "seal", slot[0], slot[1],
                    self.gen[slot] if gen is None else gen)

    def seal(self, slot, plaintext: bytes) -> bytes:
        hdr = HDR.pack(slot[0], slot[1], self.gen[slot], self.epoch)
        nonce = os.urandom(12)
        return hdr + nonce + AESGCMSIV(self.slot_key(slot)).encrypt(nonce, plaintext, _lab(["seal", self.identity]) + hdr)

    def open(self, blob: bytes, slot) -> bytes:
        return open_with(self.slot_key(slot), self.identity, blob, slot)


def open_with(key: bytes, identity: str, blob: bytes, slot) -> bytes:
    if len(blob) < HDR.size + 12 + 16: raise KAIError("blob too short")
    hdr = blob[:HDR.size]
    k, d, gen, epoch = HDR.unpack(hdr)
    if (k, d) != tuple(slot): raise KAIError("record does not belong to this slot")
    try:
        return AESGCMSIV(key).decrypt(blob[HDR.size:HDR.size + 12], blob[HDR.size + 12:], _lab(["seal", identity]) + hdr)
    except InvalidTag:
        raise KAIError("wrong key, stale generation, or tampered") from None


# ------------------------------------------------------------------ anyone can be a verifier
class Verifier:
    """Holds only the identity public key. Follows the certificate chain one epoch at a time.
    fresh_only=True accepts signatures from the newest known epoch only."""

    def __init__(self, identity: str, identity_pub: tuple, fresh_only: bool = False):
        self.identity, self.fresh_only = identity, fresh_only
        self.certs = {0: Cert(identity, 0, identity_pub, b"", 0, ())}
        self.latest = 0
        self.equivocations = []            # two valid, different certificates for one epoch = proof of a clone

    def accept_cert(self, c: Cert) -> bool:
        if c.identity != self.identity or c.epoch < 1 or c.epoch > self.latest + 1: return False
        if not _verify2(self.certs[c.epoch - 1].pub, c.sigs, c.body()): return False
        if c.epoch <= self.latest:
            if c.body() != self.certs[c.epoch].body(): self.equivocations.append((self.certs[c.epoch], c))
            return False
        self.certs[c.epoch] = c; self.latest = c.epoch
        return True

    def verify(self, message: bytes, s: Signature) -> bool:
        if s.epoch not in self.certs or (self.fresh_only and s.epoch != self.latest): return False
        return _verify2(self.certs[s.epoch].pub, s.sigs, s.body(self.identity, message))
