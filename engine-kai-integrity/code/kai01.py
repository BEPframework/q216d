"""
kai01.py — KAI-01, generation 1: an experimental sponge hash on the Q216D Rocket state
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

EXPERIMENTAL. Not reviewed. Do not use alone to protect anything; use dual_hash(), which is
never weaker than SHA3-256.

State   One Rocket = 12 thrusters x 12 densities x 9 dimensions x 2 poles = 2,592 bits (Q2592D).
        Stored as a 12 x 12 grid of 18-bit words: bits 0-8 are the VOID poles of dimensions 1-9,
        bits 9-17 the VECTOR poles.
Round   theta   every word absorbs the parity of the neighbouring thrusters and neighbouring densities
        rho     each word is rotated by its own fixed amount (mixes VOID and VECTOR bits)
        pi      words move (t, k) -> (k, t + k); on odd squares the Mirror Bridge map is applied:
                dimension d -> 10 - d and the poles swap           (Section 6 v2, Definition 6.1)
        chi     the only nonlinear step: along the nine dimensions of each pole,
                a[d] ^= (NOT a[d+1]) AND a[d+2]
        iota    an 18-bit round constant from the binary digits of the golden ratio
Sponge  rate 2,048 bits (256 bytes), capacity 544 bits, 24 rounds, 256-bit output.
All operations are exact integer bit operations: no floats, no randomness.
"""
from __future__ import annotations

import hashlib
from math import isqrt

import numpy as np

T = K = 12
MASK = (1 << 18) - 1
NBITS = 2592
RATE_BYTES = 256
ROUNDS = 24
U = np.uint32

_n = np.arange(144).reshape(12, 12)
ROT = ((_n * (_n + 1) // 2) % 18).astype(U)                       # triangular numbers, like Keccak's rho
_a, _b = np.meshgrid(np.arange(12), np.arange(12), indexing="ij")
PI_T, PI_K = (_b - _a) % 12, _a                                    # new[a][b] = old[(b - a) % 12][a]
ODD = ((_a + _b) % 2 == 1)
BR9 = np.array([int(f"{i:09b}"[::-1], 2) for i in range(512)], dtype=U)   # dimension d -> 10 - d


def _phi_constants(n: int) -> list:
    bits = 18 * n
    frac = (isqrt(5 << (2 * bits)) - (1 << bits)) // 2             # floor(((sqrt 5 - 1) / 2) * 2^bits)
    return [(frac >> (18 * (n - 1 - i))) & MASK for i in range(n)]


RC = _phi_constants(64)                                            # fractional bits of (1 + sqrt 5) / 2


def rot(x, r: int):
    r %= 18
    return x if r == 0 else ((x << U(r)) | (x >> U(18 - r))) & U(MASK)


def theta(S):
    P = np.bitwise_xor.reduce(S, axis=2)                           # parity of each thruster   (N, 12)
    Q = np.bitwise_xor.reduce(S, axis=1)                           # parity of each density    (N, 12)
    dP = rot(np.roll(P, 1, axis=1), 1) ^ np.roll(P, -1, axis=1)
    dQ = rot(np.roll(Q, 1, axis=1), 5) ^ rot(np.roll(Q, -1, axis=1), 11)
    return S ^ dP[:, :, None] ^ dQ[:, None, :]


def rho(S):
    return ((S << ROT) | (S >> (U(18) - ROT))) & U(MASK)


def pi(S):
    S = S[:, PI_T, PI_K]
    mirrored = BR9[S >> U(9)] | (BR9[S & U(511)] << U(9))          # poles swap, dimensions reverse
    return np.where(ODD, mirrored, S)


def _chi9(a):
    r1 = ((a >> U(1)) | (a << U(8))) & U(511)
    r2 = ((a >> U(2)) | (a << U(7))) & U(511)
    return a ^ (~r1 & r2 & U(511))


def chi(S):
    return _chi9(S & U(511)) | (_chi9(S >> U(9)) << U(9))


def linear(S):
    """theta, rho, pi together: the linear part of a round (used for difference propagation)."""
    return pi(rho(theta(S)))


def permute(S, rounds: int = ROUNDS, start: int = 0):
    """S: uint32 array (N, 12, 12) of 18-bit words. Returns the state after `rounds` rounds."""
    for r in range(start, start + rounds):
        S = chi(linear(S))
        S[:, 0, 0] ^= U(RC[r])
    return S


def _to_words(block: bytes):
    x = int.from_bytes(block, "little")
    return np.array([(x >> (18 * i)) & MASK for i in range(144)], dtype=U).reshape(1, 12, 12)


def _to_bytes(S) -> bytes:
    x = 0
    for i, w in enumerate(S.reshape(-1)):
        x |= int(w) << (18 * i)
    return x.to_bytes(324, "little")


def kai01(data: bytes, rounds: int = ROUNDS, out: int = 32) -> bytes:
    p = bytearray(data) + b"\x06"
    while len(p) % RATE_BYTES: p += b"\x00"
    p[-1] |= 0x80
    S = np.zeros((1, 12, 12), dtype=U)
    for off in range(0, len(p), RATE_BYTES):
        S = permute(S ^ _to_words(bytes(p[off:off + RATE_BYTES])), rounds)
    return _to_bytes(S)[:out]


def dual_hash(data: bytes) -> bytes:
    """SHA3-256 over (SHA3-256(data) || KAI-01(data)). A collision here needs a SHA3-256 collision
    in the inner or outer hash, so this is no weaker than SHA3-256 whatever happens to KAI-01."""
    return hashlib.sha3_256(b"KAI-01-dual" + hashlib.sha3_256(data).digest() + kai01(data)).digest()


if __name__ == "__main__":
    for m in (b"", b"abc", b"Q216D"):
        print(repr(m), kai01(m).hex())
