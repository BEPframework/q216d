"""
q216d_kai3r.py — Q216D-KAI v3 with replay protection for signed messages (December 14, 2026)
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC

Gap closed: in v3 a valid co-signed message could be accepted again (replayed) within its epoch,
because the signature bound the epoch and event-log root but no per-message number, and the
verifier kept no record of what it had accepted.

Fix (standard practice, as in IPsec and TLS record numbers):
  * every signed message carries a sequence number, starting at 1 and never reused by the signer;
    both devices sign SHA3("KAI3R-seq" || seq || SHA3(message)), so the number cannot be changed;
  * the verifier keeps the highest number it has accepted and a 64-wide window of recent numbers.
    It accepts a number once: higher than anything seen, or inside the window and not yet seen.
    Anything older than the window, or seen before, is refused. The signature is checked BEFORE
    the window moves, so a forged number cannot push the window forward.
Limits: the signer's counter must be stored with the device state (restoring an old backup would
reuse numbers, which the verifier then refuses); each verifier keeps its own window, so a message
can still be shown once to each different verifier.
"""
from __future__ import annotations

from dataclasses import dataclass

import q216d_kai3 as K
from q216d_kai3 import sha3

WINDOW = 64


def seq_hash(seq: int, message: bytes) -> bytes:
    return sha3(b"KAI3R-seq" + seq.to_bytes(8, "big") + sha3(message))


@dataclass(frozen=True)
class Sig3R:
    seq: int
    sig: K.Sig3


class PairR(K.Pair):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.msg_seq = 0

    def sign(self, message: bytes) -> Sig3R:
        self.msg_seq += 1
        mh = seq_hash(self.msg_seq, message)
        s = K.Sig3(self.A.epoch, self.A.root(), len(self.A.leaves), self.A.sign_msg(mh), self.link.call("sign_msg", mh))
        return Sig3R(self.msg_seq, s)


class VerifierR(K.Verifier3):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.top, self.seen = 0, 0                       # highest accepted number; bitmap of the last WINDOW

    def _signature_ok(self, message: bytes, sr: Sig3R) -> bool:
        s = sr.sig
        if s.epoch not in self.pubs or (self.fresh_only and s.epoch != self.latest): return False
        if self.revoked_from is not None and s.epoch >= self.revoked_from: return False
        pa, pb = self.pubs[s.epoch]
        body = s.body(self.identity, seq_hash(sr.seq, message))
        return K._verify2(pa, s.sigsA, body) and K._verify2(pb, s.sigsB, body)

    def verify(self, message: bytes, sr) -> bool:
        if not isinstance(sr, Sig3R) or sr.seq < 1: return False
        if not self._signature_ok(message, sr): return False
        q = sr.seq
        if q > self.top:
            self.seen = ((self.seen << (q - self.top)) | 1) & ((1 << WINDOW) - 1)
            self.top = q
            return True
        off = self.top - q
        if off >= WINDOW or (self.seen >> off) & 1: return False
        self.seen |= 1 << off
        return True
