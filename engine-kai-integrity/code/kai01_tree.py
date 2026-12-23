"""
kai01_tree.py — KAI-01 fractal tree mode ("KAI-T"), built on KAI-01 generation 2
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026  EXPERIMENTAL, not reviewed.

The message is cut into Thruster chunks (1,024 bytes). Every 12 Thrusters form a Rocket, every
12 Rockets a Galaxy, then Cluster, Nebula, Universe: each node hashes the digests of its (up to)
12 children, so the tree has the same 12-fold self-similarity as the Q216D hierarchy.

Encoding (every node input says what it is, so no node can be mistaken for another):
  leaf  (Thruster)   F( 0x00 || chunk )
  inner (level L>=1) F( 0x01 || L || n || d_1 || ... || d_n )        n = number of children (1..12)
  root               F( "KAI-T root" || params || total length (8 bytes) || input of the top node )
F is KAI-01 generation 2 with its own padding domain byte (0x0B, not 0x07), so a tree node can never
equal plain KAI-01 of any message. Leaves of equal length are hashed in one batched call (the
"fractal parallelism": a whole level at once).
"""
from __future__ import annotations

import hashlib

import numpy as np

import kai01 as H
import kai01_gen2 as G

U = np.uint32
CHUNK = 1024
FANOUT = 12
TREE_DOMAIN = 0x0B
LEVEL_NAMES = ["Thruster", "Rocket", "Galaxy", "Cluster", "Nebula", "Universe"]
PARAMS = b"KAI-T v1" + CHUNK.to_bytes(4, "little") + bytes([FANOUT])
ROOT_TAG = b"KAI-T root"


# ---------------- batched F ----------------
def _pad(data: bytes) -> bytes:
    p = bytearray(data) + bytes([TREE_DOMAIN])
    while len(p) % H.RATE_BYTES:
        p += b"\x00"
    p[-1] |= 0x80
    return bytes(p)


def _blocks_to_words(blocks: np.ndarray) -> np.ndarray:
    """blocks (N, 256) uint8 -> (N, 12, 12) uint32 words, same bit layout as kai01._to_words."""
    n = blocks.shape[0]
    bits = np.unpackbits(blocks, axis=1, bitorder="little")              # (N, 2048)
    full = np.zeros((n, 2592), dtype=np.uint8)
    full[:, :2048] = bits
    w = (full.reshape(n, 144, 18).astype(np.uint32) << np.arange(18, dtype=np.uint32)).sum(2, dtype=np.uint32)
    return w.reshape(n, 12, 12)


def _words_to_digest(S: np.ndarray) -> np.ndarray:
    """(N,12,12) -> (N, 32) uint8: first 256 bits of the state (as kai01._to_bytes()[:32])."""
    n = S.shape[0]
    w = S.reshape(n, 144)[:, :15]
    bits = ((w[:, :, None] >> np.arange(18, dtype=np.uint32)) & 1).astype(np.uint8).reshape(n, 270)[:, :256]
    return np.packbits(bits, axis=1, bitorder="little")


def F_batch(inputs: list) -> list:
    """KAI-01 generation 2 (tree domain) of several inputs; inputs of equal padded length share a batch."""
    out = [None] * len(inputs)
    groups = {}
    for i, d in enumerate(inputs):
        groups.setdefault(len(_pad(d)), []).append(i)
    for plen, idxs in groups.items():
        padded = np.frombuffer(b"".join(_pad(inputs[i]) for i in idxs), dtype=np.uint8).reshape(len(idxs), plen)
        S = np.zeros((len(idxs), 12, 12), dtype=U)
        for off in range(0, plen, H.RATE_BYTES):
            S = G.permute(S ^ _blocks_to_words(padded[:, off:off + H.RATE_BYTES].copy()))
        dig = _words_to_digest(S)
        for j, i in enumerate(idxs):
            out[i] = dig[j].tobytes()
    return out


def F(data: bytes) -> bytes:
    """Reference single-input F, written the slow way with kai01's own converters (used to check F_batch)."""
    p = _pad(data)
    S = np.zeros((1, 12, 12), dtype=U)
    for off in range(0, len(p), H.RATE_BYTES):
        S = G.permute(S ^ H._to_words(p[off:off + H.RATE_BYTES]))
    return H._to_bytes(S)[:32]


# ---------------- tree ----------------
def leaf_input(chunk: bytes) -> bytes:
    return b"\x00" + chunk


def inner_input(level: int, child_digests: list) -> bytes:
    return b"\x01" + bytes([level, len(child_digests)]) + b"".join(child_digests)


def chunks_of(msg: bytes) -> list:
    return [msg[i:i + CHUNK] for i in range(0, len(msg), CHUNK)] or [b""]


def build_levels(msg: bytes, Fb=F_batch):
    """Return (levels, top_input): levels[L] = list of digests at level L; top_input = input of the top node."""
    leaves_in = [leaf_input(c) for c in chunks_of(msg)]
    if len(leaves_in) == 1:
        return [[None]], leaves_in[0]
    levels = [Fb(leaves_in)]
    L = 0
    while True:
        cur = levels[-1]
        groups = [cur[i:i + FANOUT] for i in range(0, len(cur), FANOUT)]
        ins = [inner_input(L + 1, g) for g in groups]
        if len(ins) == 1:
            return levels, ins[0]
        levels.append(Fb(ins))
        L += 1


def root_input(msg_len: int, top_input: bytes) -> bytes:
    return ROOT_TAG + PARAMS + msg_len.to_bytes(8, "little") + top_input


def kai_tree(msg: bytes, Fb=F_batch) -> bytes:
    _, top = build_levels(msg, Fb)
    return Fb([root_input(len(msg), top)])[0]


def depth(msg_len: int) -> int:
    n = max(1, -(-msg_len // CHUNK))
    d = 0
    while n > 1:
        n = -(-n // FANOUT)
        d += 1
    return d


# ---------------- inclusion proofs ----------------
def prove(msg: bytes, i: int):
    """Proof that chunk i belongs to msg: at each level, the digests of the other children of the node."""
    levels, top = build_levels(msg)
    path = []
    pos = i
    for L, digs in enumerate(levels):
        g = pos // FANOUT
        group = digs[g * FANOUT:(g + 1) * FANOUT]
        path.append({"index": pos % FANOUT, "siblings": [d for k, d in enumerate(group) if k != pos % FANOUT]})
        pos = g
    return {"chunk_index": i, "msg_len": len(msg), "path": path}


def verify(root: bytes, chunk: bytes, proof) -> bool:
    try:
        d = F_batch([leaf_input(chunk)])[0]
        if proof["msg_len"] <= CHUNK:                     # single-chunk message: the leaf is the top node
            return F_batch([root_input(proof["msg_len"], leaf_input(chunk))])[0] == root
        n_levels = len(proof["path"])
        if n_levels != depth(proof["msg_len"]):
            return False
        for L, step in enumerate(proof["path"]):
            kids = list(step["siblings"])
            kids.insert(step["index"], d)
            if len(kids) > FANOUT:
                return False
            node_in = inner_input(L + 1, kids)
            if L == n_levels - 1:
                return F_batch([root_input(proof["msg_len"], node_in)])[0] == root
            d = F_batch([node_in])[0]
    except Exception:
        return False
    return False


# ---------------- the naive tree, for comparison only ----------------
def naive_tree(msg: bytes) -> bytes:
    """Textbook Merkle tree with no tags: leaf = SHA3(chunk), node = SHA3(children). Shown to be unsafe."""
    h = lambda b: hashlib.sha3_256(b).digest()
    level = [h(c) for c in chunks_of(msg)]
    if len(level) == 1:
        return level[0]
    while len(level) > 1:
        level = [h(b"".join(level[i:i + FANOUT])) for i in range(0, len(level), FANOUT)]
    return level[0]


def leaf_digests(chs: list) -> list:
    """Digests of a list of Thruster chunks (top-level function so a process pool can use it)."""
    return F_batch([leaf_input(c) for c in chs])
