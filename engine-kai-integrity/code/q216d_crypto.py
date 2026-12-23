"""
q216d_crypto.py — Q216D security layer, v2.1
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

Implements Section 7 v2.1 of the Q216D Mathematical Formalization:

  UserKeys            per-user key ring: separate keys per purpose, per (density, dimension),
                      and forward secrecy through one-way epoch ratcheting
  TrajectoryHasher    streaming, keyed, length-bound trajectory fingerprint (HMAC-SHA3-256)
  seal / open_sealed  dimension-bound authenticated encryption (AES-256-GCM-SIV) with
                      user/density/dimension/slot/version bound in, and rollback protection
  link_*              hybrid post-quantum key sharing for thruster links (X25519 + ML-KEM-768):
                      stays secure if EITHER algorithm holds

Security comes from standard primitives (SHA3-256, HMAC, HKDF, AES-GCM-SIV, X25519, ML-KEM).
Q216D supplies the structure (users, epochs, densities, dimensions, slots, trajectories).

Requires: Python 3.9+, cryptography >= 42 (ML-KEM link functions need a build with ML-KEM).
Run this file directly to execute the self-test.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import struct
from dataclasses import dataclass, field

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCMSIV
except ImportError as e:  # pragma: no cover
    raise ImportError("q216d_crypto needs cryptography >= 42 (pip install -U cryptography)") from e

VERSION = b"Q216D-v2.1"
FIXED_SCALE = 10**9          # fixed-point resolution for |Psi|: 1e-9
STATE_BITS = 216             # 12 densities x 9 dimensions x 2 representations
MAX_DENSITY = 2**16 - 1      # density count is unbounded in the model; cap the encoding
NONCE_LEN = 12


class Q216DSecurityError(Exception):
    """Raised when verification fails: bad tag, wrong key, tampering, rollback, wrong slot."""


# ---------------------------------------------------------------- helpers
def _hkdf(key: bytes, info: bytes, length: int = 32) -> bytes:
    return HKDF(algorithm=hashes.SHA3_256(), length=length, salt=VERSION, info=info).derive(key)


def _label(*parts) -> bytes:
    # Length-prefixed fields so different label lists can never encode to the same bytes.
    out = bytearray(VERSION)
    for p in parts:
        b = p if isinstance(p, bytes) else str(p).encode()
        out += struct.pack(">H", len(b)) + b
    return bytes(out)


def to_fixed(value: float) -> int:
    """Convert a float |Psi| to fixed-point. Prefer computing Psi in fixed-point inside the
    engine; converting floats can still split at an exact rounding boundary (rare)."""
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("|Psi| must be finite")
    q = int(round(value * FIXED_SCALE))
    if not -(2**63) <= q < 2**63:
        raise ValueError("|Psi| out of range for 64-bit fixed-point")
    return q


def constant_time_equal(a: bytes, b: bytes) -> bool:
    return hmac.compare_digest(a, b)


# ---------------------------------------------------------------- keys
@dataclass
class UserKeys:
    """Per-user key ring. Holds only the CURRENT epoch secret; older epochs are discarded.

    Create with UserKeys.new(user_id) or UserKeys.from_master(user_id, master).
    The master secret is consumed: only epoch 0 is derived from it and the master is not kept.
    Store `export_epoch_secret()` in a hardware keystore / OS keychain, never in plain files.
    Python cannot guarantee memory wiping; treat this as best-effort forward secrecy.
    """
    user_id: str
    epoch: int
    _epoch_secret: bytes = field(repr=False)

    @classmethod
    def new(cls, user_id: str) -> "UserKeys":
        return cls.from_master(user_id, os.urandom(32))

    @classmethod
    def from_master(cls, user_id: str, master: bytes) -> "UserKeys":
        if len(master) < 32:
            raise ValueError("master secret must be at least 32 random bytes")
        return cls(user_id, 0, _hkdf(master, _label("epoch-0", user_id)))

    @classmethod
    def restore(cls, user_id: str, epoch: int, epoch_secret: bytes) -> "UserKeys":
        return cls(user_id, epoch, epoch_secret)

    def export_epoch_secret(self) -> bytes:
        return self._epoch_secret

    def ratchet(self) -> None:
        """Move to the next epoch. One-way: the new secret cannot be used to recover the old one.
        Data sealed in older epochs becomes unreadable unless re-sealed first."""
        self._epoch_secret = _hkdf(self._epoch_secret, _label("ratchet", self.user_id, self.epoch + 1))
        self.epoch += 1

    def trajectory_key(self) -> bytes:
        return _hkdf(self._epoch_secret, _label("traj", self.user_id, self.epoch))

    def dimension_key(self, density: int, dimension: int) -> bytes:
        if not (1 <= density <= MAX_DENSITY and 1 <= dimension <= 9):
            raise ValueError("density must be >= 1, dimension must be 1..9")
        return _hkdf(self._epoch_secret, _label("seal", self.user_id, self.epoch, density, dimension))


# ---------------------------------------------------------------- trajectory hash
class TrajectoryHasher:
    """Streaming keyed trajectory fingerprint (Definitions 7.3-7.4, v2.1).

        H_0     = MAC(K_traj, "init" || user || epoch)
        H_{i+1} = MAC(K_traj, H_i || i(8) || q_i(8, signed) || state_i(28))
        H_T     = MAC(K_traj, "final" || n(8) || H_n)

    q_i is |Psi(t_i)| in fixed-point (int). state_i is the 216-bit dimension-state word.
    """

    def __init__(self, keys: UserKeys):
        self._key = keys.trajectory_key()
        self._h = self._mac(_label("init", keys.user_id, keys.epoch))
        self._n = 0
        self._done = False
        self.epoch = keys.epoch

    def _mac(self, data: bytes) -> bytes:
        return hmac.new(self._key, data, hashlib.sha3_256).digest()

    def update(self, psi_fixed: int, state_bits: int = 0) -> None:
        if self._done:
            raise RuntimeError("hasher already finalized")
        if not isinstance(psi_fixed, int):
            raise TypeError("psi_fixed must be an int (use to_fixed() or a fixed-point engine)")
        if not 0 <= state_bits < 2**STATE_BITS:
            raise ValueError("state_bits must fit in 216 bits")
        self._h = self._mac(self._h + struct.pack(">Qq", self._n, psi_fixed) + state_bits.to_bytes(28, "big"))
        self._n += 1

    def finalize(self) -> bytes:
        self._done = True
        return self._mac(b"final" + struct.pack(">Q", self._n) + self._h)


def trajectory_hash(keys: UserKeys, frames) -> bytes:
    """frames: iterable of (psi_fixed:int, state_bits:int) or psi_fixed:int."""
    t = TrajectoryHasher(keys)
    for f in frames:
        t.update(*f) if isinstance(f, tuple) else t.update(f)
    return t.finalize()


def verify_trajectory(keys: UserKeys, frames, expected: bytes) -> bool:
    return constant_time_equal(trajectory_hash(keys, frames), expected)


# ---------------------------------------------------------------- versions (rollback guard)
class VersionStore:
    """Latest accepted version per (user, density, dimension, slot).
    In-memory reference implementation. In production, persist it where an attacker cannot
    roll it back: a server, a hardware monotonic counter, or a signed append-only log."""

    def __init__(self):
        self._v: dict[tuple, int] = {}

    def latest(self, key: tuple) -> int:
        return self._v.get(key, 0)

    def bump(self, key: tuple) -> int:
        self._v[key] = self.latest(key) + 1
        return self._v[key]


# ---------------------------------------------------------------- sealing
_HDR = struct.Struct(">BIHBQQ")   # format, epoch, density, dimension, slot, version
_FORMAT = 1


def seal(keys: UserKeys, store: VersionStore, density: int, dimension: int, slot: int,
         plaintext: bytes) -> bytes:
    """Encrypt + authenticate data bound to (user, epoch, density, dimension, slot, version).
    Returns a self-describing blob: header || nonce || ciphertext."""
    vkey = (keys.user_id, density, dimension, slot)
    version = store.bump(vkey)
    header = _HDR.pack(_FORMAT, keys.epoch, density, dimension, slot, version)
    ad = _label("seal-ad", keys.user_id) + header
    nonce = os.urandom(NONCE_LEN)   # GCM-SIV: a repeated nonce does not leak plaintext
    ct = AESGCMSIV(keys.dimension_key(density, dimension)).encrypt(nonce, plaintext, ad)
    return header + nonce + ct


def open_sealed(keys: UserKeys, store: VersionStore, blob: bytes, *, density: int,
                dimension: int, slot: int) -> bytes:
    """Decrypt a sealed blob. The CALLER states where it expects the record to live; a record
    moved to another slot/dimension, from an old version, or tampered with is refused."""
    if len(blob) < _HDR.size + NONCE_LEN + 16:
        raise Q216DSecurityError("blob too short")
    header, nonce, ct = blob[:_HDR.size], blob[_HDR.size:_HDR.size + NONCE_LEN], blob[_HDR.size + NONCE_LEN:]
    fmt, epoch, d_k, d_d, d_slot, version = _HDR.unpack(header)
    if fmt != _FORMAT:
        raise Q216DSecurityError("unknown format")
    if epoch != keys.epoch:
        raise Q216DSecurityError(f"sealed in epoch {epoch}; key ring is at epoch {keys.epoch}")
    if (d_k, d_d, d_slot) != (density, dimension, slot):
        raise Q216DSecurityError("record does not belong to this density/dimension/slot")
    if version != store.latest((keys.user_id, density, dimension, slot)):
        raise Q216DSecurityError("stale or unknown version (rollback refused)")
    ad = _label("seal-ad", keys.user_id) + header
    try:
        return AESGCMSIV(keys.dimension_key(density, dimension)).decrypt(nonce, ct, ad)
    except InvalidTag:
        raise Q216DSecurityError("authentication failed (wrong key or tampered)") from None


# ---------------------------------------------------------------- hybrid PQ link sharing
def _pq():
    try:
        from cryptography.hazmat.primitives.asymmetric import mlkem, x25519
    except ImportError as e:
        raise ImportError("link functions need a cryptography build with ML-KEM "
                          "(pip install -U cryptography)") from e
    return mlkem, x25519


@dataclass
class LinkIdentity:
    """A thruster owner's long-term link keypair: X25519 + ML-KEM-768."""
    x_priv: object
    k_priv: object

    @classmethod
    def generate(cls) -> "LinkIdentity":
        mlkem, x25519 = _pq()
        return cls(x25519.X25519PrivateKey.generate(), mlkem.MLKEM768PrivateKey.generate())

    def public(self) -> tuple[bytes, bytes]:
        return self.x_priv.public_key().public_bytes_raw(), self.k_priv.public_key().public_bytes_raw()


def _combine(ss_x: bytes, ss_k: bytes, transcript: bytes) -> bytes:
    # Both shared secrets feed the KDF: the result is safe if either X25519 or ML-KEM holds.
    return _hkdf(ss_x + ss_k, _label("link", hashlib.sha3_256(transcript).digest()))


def link_wrap(dimension_key: bytes, recipient_public: tuple[bytes, bytes], context: str) -> bytes:
    """Share one dimension key with another user (thruster link) using hybrid encryption."""
    mlkem, x25519 = _pq()
    rx_pub = x25519.X25519PublicKey.from_public_bytes(recipient_public[0])
    rk_pub = mlkem.MLKEM768PublicKey.from_public_bytes(recipient_public[1])
    eph = x25519.X25519PrivateKey.generate()
    eph_pub = eph.public_key().public_bytes_raw()
    ss_x = eph.exchange(rx_pub)
    ss_k, kem_ct = rk_pub.encapsulate()
    transcript = _label("wrap", context) + eph_pub + kem_ct + recipient_public[0] + recipient_public[1]
    wrap_key = _combine(ss_x, ss_k, transcript)
    nonce = os.urandom(NONCE_LEN)
    ct = AESGCMSIV(wrap_key).encrypt(nonce, dimension_key, transcript)
    return eph_pub + kem_ct + nonce + ct


def link_unwrap(me: LinkIdentity, wrapped: bytes, context: str) -> bytes:
    mlkem, x25519 = _pq()
    eph_pub, kem_ct = wrapped[:32], wrapped[32:32 + 1088]
    nonce, ct = wrapped[1120:1132], wrapped[1132:]
    my_x, my_k = me.public()
    ss_x = me.x_priv.exchange(x25519.X25519PublicKey.from_public_bytes(eph_pub))
    ss_k = me.k_priv.decapsulate(kem_ct)
    transcript = _label("wrap", context) + eph_pub + kem_ct + my_x + my_k
    try:
        return AESGCMSIV(_combine(ss_x, ss_k, transcript)).decrypt(nonce, ct, transcript)
    except InvalidTag:
        raise Q216DSecurityError("link unwrap failed (wrong recipient, context, or tampered)") from None


# ---------------------------------------------------------------- self-test
def _self_test() -> None:
    import random
    ok = lambda name, cond: print(f"  [{'PASS' if cond else 'FAIL'}] {name}") or cond
    results = []
    print("q216d_crypto v2.1 self-test\n")

    alice, bob = UserKeys.new("alice"), UserKeys.new("bob")
    rnd = random.Random(1)
    frames = [(to_fixed(rnd.uniform(0, 50)), rnd.getrandbits(216)) for _ in range(500)]
    h = trajectory_hash(alice, frames)

    print("Trajectory fingerprint")
    results.append(ok("verifies for the owner", verify_trajectory(alice, frames, h)))
    swapped = frames[:]; swapped[3], swapped[31] = swapped[31], swapped[3]
    results.append(ok("swapping two frames changes it", not verify_trajectory(alice, swapped, h)))
    results.append(ok("appending a frame changes it (no extension)", not verify_trajectory(alice, frames + [(1, 0)], h)))
    results.append(ok("dropping the last frame changes it", not verify_trajectory(alice, frames[:-1], h)))
    tweak = frames[:]; tweak[100] = (tweak[100][0] + 1, tweak[100][1])
    flips = bin(int.from_bytes(h, "big") ^ int.from_bytes(trajectory_hash(alice, tweak), "big")).count("1")
    results.append(ok(f"1e-9 change flips ~half the bits ({flips}/256)", 100 < flips < 156))
    results.append(ok("another user gets an unrelated fingerprint", trajectory_hash(bob, frames) != h))
    a, b = 516.9063382672535, 516.9063382672537
    results.append(ok("float noise in the last digits is absorbed by fixed-point", to_fixed(a) == to_fixed(b)))

    print("Sealing")
    store = VersionStore()
    v1 = seal(alice, store, 5, 3, 7, b"balance=10")
    v2 = seal(alice, store, 5, 3, 7, b"balance=0")
    results.append(ok("owner opens the latest record", open_sealed(alice, store, v2, density=5, dimension=3, slot=7) == b"balance=0"))
    def refused(fn):
        try: fn(); return False
        except Q216DSecurityError: return True
    results.append(ok("rollback to old version refused", refused(lambda: open_sealed(alice, store, v1, density=5, dimension=3, slot=7))))
    results.append(ok("moving the record to slot 9 refused", refused(lambda: open_sealed(alice, store, v2, density=5, dimension=3, slot=9))))
    results.append(ok("moving the record to dimension 4 refused", refused(lambda: open_sealed(alice, store, v2, density=5, dimension=4, slot=7))))
    t = bytearray(v2); t[-5] ^= 1
    results.append(ok("one flipped bit refused", refused(lambda: open_sealed(alice, store, bytes(t), density=5, dimension=3, slot=7))))
    # Attacker edits the header to relabel the record as slot 6 (where version 2 also exists),
    # so every plain-text check passes and only the cryptographic binding can catch it.
    store.bump(("alice", 5, 3, 6)); store.bump(("alice", 5, 3, 6))
    forged = bytearray(v2); forged[15] ^= 1   # slot field low byte: 7 -> 6
    results.append(ok("relabeled header refused by the crypto itself", refused(lambda: open_sealed(alice, store, bytes(forged), density=5, dimension=3, slot=6))))
    results.append(ok("a different key ring cannot open alice's record", refused(lambda: open_sealed(
        UserKeys.restore("alice", alice.epoch, os.urandom(32)), store, v2, density=5, dimension=3, slot=7))))
    k53, k54 = alice.dimension_key(5, 3), alice.dimension_key(5, 4)
    results.append(ok("dimension keys are independent", k53 != k54))

    print("Forward secrecy")
    old_secret = alice.export_epoch_secret()
    alice.ratchet()
    results.append(ok("after ratchet, epoch advanced and keys changed", alice.epoch == 1 and alice.dimension_key(5, 3) != k53))
    results.append(ok("old-epoch record refused by new key ring", refused(lambda: open_sealed(alice, store, v2, density=5, dimension=3, slot=7))))
    results.append(ok("new secret is not the old one", alice.export_epoch_secret() != old_secret))

    print("Hybrid post-quantum link (X25519 + ML-KEM-768)")
    try:
        bob_id = LinkIdentity.generate()
        wrapped = link_wrap(alice.dimension_key(5, 3), bob_id.public(), "alice->bob d5/dim3")
        results.append(ok("bob unwraps the shared dimension key", link_unwrap(bob_id, wrapped, "alice->bob d5/dim3") == alice.dimension_key(5, 3)))
        eve = LinkIdentity.generate()
        results.append(ok("eve cannot unwrap it", refused(lambda: link_unwrap(eve, wrapped, "alice->bob d5/dim3"))))
        results.append(ok("wrong context refused", refused(lambda: link_unwrap(bob_id, wrapped, "alice->bob d5/dim4"))))
        tw = bytearray(wrapped); tw[200] ^= 1
        results.append(ok("tampered KEM ciphertext refused", refused(lambda: link_unwrap(bob_id, bytes(tw), "alice->bob d5/dim3"))))
    except ImportError as e:
        print(f"  [SKIP] {e}")

    print(f"\n{sum(results)}/{len(results)} checks passed")


if __name__ == "__main__":
    _self_test()
