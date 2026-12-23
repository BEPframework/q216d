"""
q216d_kai3.py — Q216D-KAI v3: two-device double helix, co-signed identity, certificate log, heartbeat entropy
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

Closes the limits recorded for KAI v2:

  Two devices          Each device holds ONE strand, its own living secret and its own signing keys.
                       Slot keys need a contribution from both; signatures and epoch certificates need
                       both devices' signatures (Ed25519 + ML-DSA-65 each). One stolen device alone can
                       neither sign, rotate, nor open anything.
  Fork alarm           Requests between the devices carry a counter under a pairing MAC. Two holders of
                       the same device state collide on the counter and the other device locks.
  Certificate log      Append-only, hash-chained, signed log. One certificate per identity and epoch.
                       Verifiers accept only logged certificates, so a clone cannot show a private chain,
                       and the owner learns of a clone the moment the log refuses a rotation.
  Revocation           An offline recovery key can log "revoked from epoch e".
  Heartbeat entropy    MixedEntropy hashes operating-system randomness together with heartbeat intervals.
                       It is never weaker than the OS source alone.

Needs q216d_fixed.py, q216d_kai2.py, cryptography >= 45. Security rests on standard primitives.
"""
from __future__ import annotations

import hashlib, hmac, multiprocessing as mp, os, pickle, struct
from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCMSIV

import q216d_fixed as QF
from q216d_kai2 import (EVENT, HDR, SLOTS, KAIError, Strand, _lab, _pub, _sig_keys, _sign2, _verify2, hkdf,
                        leaf_hash, merkle_proof, merkle_root, open_with, verify_disclosure)

sha3 = lambda b: hashlib.sha3_256(b).digest()
GENESIS = sha3(b"Q216D-KAI-v3 log genesis")


# ------------------------------------------------------------------ records
@dataclass(frozen=True)
class Cert3:
    identity: str
    epoch: int
    pubA: tuple
    pubB: tuple
    root: bytes
    n_events: int
    sigsA: tuple = ()
    sigsB: tuple = ()

    def body(self) -> bytes:
        return _lab(["cert3", self.identity, self.epoch, *self.pubA, *self.pubB, self.root, self.n_events])


@dataclass(frozen=True)
class Sig3:
    epoch: int
    root: bytes
    n_events: int
    sigsA: tuple = ()
    sigsB: tuple = ()

    def body(self, identity: str, msg_hash: bytes) -> bytes:
        return _lab(["sig3", identity, self.epoch, self.root, self.n_events, msg_hash])


@dataclass(frozen=True)
class Revoke:
    identity: str
    from_epoch: int
    sigs: tuple = ()

    def body(self) -> bytes:
        return _lab(["revoke", self.identity, self.from_epoch])


# ------------------------------------------------------------------ entropy
class MixedEntropy:
    """fresh = SHA3(os_source(32) || next `beats_per_call` heartbeat intervals).
    Credit 1.5 bits per beat (half the lowest value measured at 8 ms resolution), so 171 beats carry 256 bits.
    If the heartbeat supply runs out it raises instead of silently falling back."""
    CREDIT_BITS_PER_BEAT = 1.5

    def __init__(self, beats, os_source=os.urandom, beats_per_call: int = 171):
        self.beats, self.os_source, self.k = iter(beats), os_source, beats_per_call

    def __call__(self, n: int) -> bytes:
        take = []
        for _ in range(self.k):
            try: take.append(next(self.beats))
            except StopIteration: raise KAIError("heartbeat supply exhausted") from None
        return sha3(self.os_source(32) + struct.pack(f">{len(take)}i", *take))[:n]


# ------------------------------------------------------------------ one device = one strand
class Device:
    def __init__(self, role: str, identity: str, seed: bytes | None = None, entropy=os.urandom, debug: bool = False):
        root = seed or os.urandom(32)
        self.role, self.identity, self.entropy, self.debug = role, identity, entropy, debug
        self.S = hkdf(root, "living", role, identity)
        self.log_key = hkdf(root, "log-salts", role, identity)
        self.strand = Strand(role, hkdf(root, "strand", role))
        self.keys = _sig_keys(self.S)
        self.gen = {s: 0 for s in SLOTS}
        self.epoch, self.leaves, self.buf = 0, [], bytearray()
        self.pair_key, self.ctr, self.locked = None, 0, False
        self._new = None

    def pub(self): return _pub(self.keys)
    def root(self): return merkle_root(self.leaves)
    def seed_share(self): return hkdf(self.S, "engine-share")

    def add_event(self, ev: bytes, leaf: bytes) -> None:
        _, _, k, d, _, _, _ = EVENT.unpack(ev)
        self.strand.on_flip((k, d), sha3(ev)); self.gen[(k, d)] += 1
        self.leaves.append(leaf); self.buf += ev

    def contribution(self, slot, gen: int) -> bytes:
        slot = tuple(slot)
        if gen != self.gen[slot]: raise KAIError("stale generation")
        return hkdf(self.strand.slot[slot], "contrib", slot[0], slot[1], gen)

    def prepare(self):
        S = hkdf(self.S, "epoch", sha3(bytes(self.buf)), self.entropy(32))
        self._new = (S, _sig_keys(S))
        return _pub(self._new[1])

    def commit(self) -> None:
        self.S, self.keys = self._new; self._new = None
        self.epoch += 1; self.buf = bytearray()
        self.strand.on_epoch(hkdf(self.S, "strand-fresh"), "epoch")

    def sign_cert(self, other_new_pub, mine_first: bool):
        mine = _pub(self._new[1])
        a, b = (mine, other_new_pub) if mine_first else (other_new_pub, mine)
        return _sign2(self.keys, Cert3(self.identity, self.epoch + 1, a, b, self.root(), len(self.leaves)).body())

    def sign_msg(self, msg_hash: bytes):
        return _sign2(self.keys, Sig3(self.epoch, self.root(), len(self.leaves)).body(self.identity, msg_hash))

    # -- requests from the paired device: counter + MAC; a second requester with the same state trips the lock
    def handle(self, ctr: int, mac: bytes, op: str, args: tuple):
        if self.locked: raise KAIError("device locked: fork detected")
        want = hmac.new(self.pair_key, struct.pack(">Q", ctr) + op.encode() + sha3(pickle.dumps(args)), hashlib.sha3_256).digest()
        if not hmac.compare_digest(mac, want): raise KAIError("bad request MAC")
        if ctr != self.ctr + 1:
            self.locked = True
            raise KAIError("device locked: fork detected")
        self.ctr = ctr
        if op == "hello": return self.pub()
        if op == "event": return self.add_event(*args)
        if op == "seed_share": return self.seed_share()
        if op == "prepare": return self.prepare()
        if op == "sign_cert": return self.sign_cert(args[0], mine_first=False)
        if op == "commit": return self.commit()
        if op == "sign_msg": return self.sign_msg(args[0])
        if op == "contrib": return self.contribution(*args)
        if op == "dump" and self.debug: return self.export()
        raise KAIError("unknown request")

    def export(self) -> dict:          # what a memory image of the device contains
        return {k: v for k, v in self.__dict__.items() if k not in ("keys", "entropy", "_new", "strand")} | {
            "slot": dict(self.strand.slot), "pool": self.strand.pool}

    @classmethod
    def restore(cls, st: dict, entropy=os.urandom) -> "Device":
        d = cls.__new__(cls); st = dict(st)
        d.strand = Strand.__new__(Strand); d.strand.name = st["role"]; d.strand.slot = st.pop("slot"); d.strand.pool = st.pop("pool")
        d.__dict__.update(st); d.gen = dict(st["gen"]); d.leaves = list(st["leaves"]); d.buf = bytearray(st["buf"])
        d.keys, d.entropy, d._new = _sig_keys(d.S), entropy, None
        return d


# ------------------------------------------------------------------ links between the two devices
class LocalLink:
    def __init__(self, B: Device, pair_key: bytes, ctr: int = 0):
        self.B, self.pair_key, self.ctr = B, pair_key, ctr
        B.pair_key = pair_key

    def _mac(self, op, args):
        self.ctr += 1
        return self.ctr, hmac.new(self.pair_key, struct.pack(">Q", self.ctr) + op.encode() + sha3(pickle.dumps(args)), hashlib.sha3_256).digest()

    def call(self, op: str, *args):
        ctr, mac = self._mac(op, args)
        return self.B.handle(ctr, mac, op, args)


def _serve(conn, role, identity, seed, pair_key, debug):
    dev = Device(role, identity, seed, debug=debug); dev.pair_key = pair_key
    conn.send(os.getpid())
    while True:
        m = conn.recv()
        if m is None: break
        try: conn.send((True, dev.handle(*m)))
        except KAIError as e: conn.send((False, str(e)))


class ProcessLink(LocalLink):
    """The second device runs as a separate operating-system process; only messages cross the pipe."""

    def __init__(self, identity: str, pair_key: bytes, seed: bytes | None = None, debug: bool = False):
        self.pair_key, self.ctr = pair_key, 0
        self.conn, child = mp.get_context("fork").Pipe()
        self.proc = mp.get_context("fork").Process(target=_serve, args=(child, "vector", identity, seed, pair_key, debug), daemon=True)
        self.proc.start(); self.pid = self.conn.recv()

    def call(self, op: str, *args):
        self.conn.send((*self._mac(op, args), op, args))
        ok, val = self.conn.recv()
        if not ok: raise KAIError(val)
        return val

    def raw(self, ctr, mac, op, args):               # used by tests to play a second requester
        self.conn.send((ctr, mac, op, args)); ok, val = self.conn.recv()
        if not ok: raise KAIError(val)
        return val

    def close(self):
        try: self.conn.send(None); self.proc.join(2)
        except Exception: pass


# ------------------------------------------------------------------ the pair, driven from the VOID device
class Pair:
    def __init__(self, identity: str, A: Device, link, epoch_len: int = 32, log: "CertLog | None" = None):
        self.identity, self.A, self.link, self.epoch_len, self.log = identity, A, link, epoch_len, log
        self.pubB = link.call("hello")
        self.identity_pub = (A.pub(), self.pubB)
        self.events, self.certs, self.alarms, self.step_n = [], [], [], 0
        self.th = QF.Thruster(self._seed(), engine="v3")
        self._prev = self._trits()

    def _seed(self): return QF.seed_from_bytes(sha3(self.A.seed_share() + self.link.call("seed_share")))
    def _trits(self): return [dm.trit() for D in self.th.densities for dm in D.dims]
    def _stab(self, j): return self.th.densities[j // 9].dims[j % 9].stab

    def step(self) -> None:
        self.th.update(); self.step_n += 1
        cur = self._trits()
        for j, (a, b) in enumerate(zip(self._prev, cur)):
            if a == b: continue
            ev = EVENT.pack(len(self.events), self.step_n, j // 9, j % 9, a, b, self._stab(j))
            salt = hmac.new(self.A.log_key, struct.pack(">Q", len(self.events)), hashlib.sha3_256).digest()
            leaf = leaf_hash(salt, ev)
            self.events.append(ev); self.A.add_event(ev, leaf); self.link.call("event", ev, leaf)
        self._prev = cur
        if self.step_n % self.epoch_len == 0: self.next_epoch()

    def next_epoch(self) -> Cert3:
        pubA = self.A.prepare(); pubB = self.link.call("prepare")
        c = Cert3(self.identity, self.A.epoch + 1, pubA, pubB, self.A.root(), len(self.A.leaves))
        c = Cert3(c.identity, c.epoch, c.pubA, c.pubB, c.root, c.n_events, self.A.sign_cert(pubB, True), self.link.call("sign_cert", pubA))
        self.A.commit(); self.link.call("commit"); self.certs.append(c)
        self.th.rng.s = self._seed()
        if self.log is not None:
            try: self.log.append_cert(c)
            except KAIError as e: self.alarms.append(f"epoch {c.epoch}: log refused rotation ({e})")
        return c

    def sign(self, message: bytes) -> Sig3:
        mh = sha3(message)
        return Sig3(self.A.epoch, self.A.root(), len(self.A.leaves), self.A.sign_msg(mh), self.link.call("sign_msg", mh))

    def _key(self, slot, gen):
        return hkdf(self.A.contribution(slot, gen) + self.link.call("contrib", slot, gen), "seal", slot[0], slot[1], gen)

    def seal(self, slot, plaintext: bytes) -> bytes:
        gen = self.A.gen[slot]; hdr = HDR.pack(slot[0], slot[1], gen, self.A.epoch); nonce = os.urandom(12)
        return hdr + nonce + AESGCMSIV(self._key(slot, gen)).encrypt(nonce, plaintext, _lab(["seal", self.identity]) + hdr)

    def open(self, blob: bytes, slot) -> bytes:
        return open_with(self._key(slot, HDR.unpack(blob[:HDR.size])[2]), self.identity, blob, slot)

    def disclose(self, i: int):
        salt = hmac.new(self.A.log_key, struct.pack(">Q", i), hashlib.sha3_256).digest()
        return self.events[i], salt, len(self.A.leaves), merkle_proof(self.A.leaves, i)


# ------------------------------------------------------------------ verifier and log
class Verifier3:
    def __init__(self, identity: str, identity_pub: tuple, recovery_pub: tuple, fresh_only: bool = False, log_pub: bytes | None = None):
        self.identity, self.recovery_pub, self.fresh_only, self.log_pub = identity, recovery_pub, fresh_only, log_pub
        self.pubs = {0: identity_pub}; self.latest = 0; self.revoked_from = None
        self.log_n, self.log_head = 0, GENESIS

    def accept_cert(self, c: Cert3) -> bool:
        if c.identity != self.identity or c.epoch != self.latest + 1: return False
        pa, pb = self.pubs[c.epoch - 1]
        if not (_verify2(pa, c.sigsA, c.body()) and _verify2(pb, c.sigsB, c.body())): return False
        self.pubs[c.epoch] = (c.pubA, c.pubB); self.latest = c.epoch
        return True

    def accept_revoke(self, r: Revoke) -> bool:
        if r.identity != self.identity or not _verify2(self.recovery_pub, r.sigs, r.body()): return False
        self.revoked_from = r.from_epoch if self.revoked_from is None else min(self.revoked_from, r.from_epoch)
        return True

    def sync(self, log: "CertLog") -> None:
        n, head, sig = log.signed_head()
        try: ed25519.Ed25519PublicKey.from_public_bytes(self.log_pub).verify(sig, struct.pack(">Q", n) + head)
        except InvalidSignature: raise KAIError("log head signature invalid") from None
        if n < self.log_n: raise KAIError("log went backwards")
        new = log.since(self.log_n); h = self.log_head
        for e in new: h = sha3(h + sha3(pickle.dumps(e)))
        if h != head: raise KAIError("log inconsistent with the head already seen")
        for e in new:
            if e[0] == "cert" and e[1].identity == self.identity: self.accept_cert(e[1])
            if e[0] == "revoke" and e[1].identity == self.identity: self.accept_revoke(e[1])
        self.log_n, self.log_head = n, head

    def verify(self, message: bytes, s: Sig3) -> bool:
        if s.epoch not in self.pubs or (self.fresh_only and s.epoch != self.latest): return False
        if self.revoked_from is not None and s.epoch >= self.revoked_from: return False
        pa, pb = self.pubs[s.epoch]; body = s.body(self.identity, sha3(message))
        return _verify2(pa, s.sigsA, body) and _verify2(pb, s.sigsB, body)


class CertLog:
    """Append-only, hash-chained, signed. Refuses a second certificate for the same identity and epoch,
    and refuses certificates that do not chain from the registered identity key."""

    def __init__(self):
        self._key = ed25519.Ed25519PrivateKey.generate()
        self.pub = self._key.public_key().public_bytes_raw()
        self.entries, self.heads, self.ids = [], [GENESIS], {}

    def _append(self, e) -> None:
        self.entries.append(e); self.heads.append(sha3(self.heads[-1] + sha3(pickle.dumps(e))))

    def register(self, identity: str, identity_pub: tuple, recovery_pub: tuple) -> None:
        if identity in self.ids: raise KAIError("identity already registered")
        self.ids[identity] = Verifier3(identity, identity_pub, recovery_pub)
        self._append(("register", identity, identity_pub, recovery_pub))

    def append_cert(self, c: Cert3) -> None:
        v = self.ids.get(c.identity)
        if v is None: raise KAIError("unknown identity")
        if c.epoch <= v.latest: raise KAIError("epoch already logged")
        if not v.accept_cert(c): raise KAIError("certificate does not chain from the logged key")
        self._append(("cert", c))

    def append_revoke(self, r: Revoke) -> None:
        v = self.ids.get(r.identity)
        if v is None or not v.accept_revoke(r): raise KAIError("invalid revocation")
        self._append(("revoke", r))

    def signed_head(self):
        n = len(self.entries)
        return n, self.heads[n], self._key.sign(struct.pack(">Q", n) + self.heads[n])

    def since(self, n: int): return self.entries[n:]


def make_revocation(recovery_seed: bytes, identity: str, from_epoch: int) -> Revoke:
    r = Revoke(identity, from_epoch)
    return Revoke(identity, from_epoch, _sign2(_sig_keys(recovery_seed), r.body()))


def recovery_pub(recovery_seed: bytes) -> tuple:
    return _pub(_sig_keys(recovery_seed))
