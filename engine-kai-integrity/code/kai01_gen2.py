"""
kai01_gen2.py — KAI-01 generation 2
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

EXPERIMENTAL. Not reviewed. Use dual_hash(), which is never weaker than SHA3-256.

Changes from generation 1 (kai01.py), each chosen by measurement (kai01g2_tests.py, kai01_linear_study.py):
  1. Nonlinear step done as VOID and VECTOR ("mirror-pair"): each strand is transformed by its partner
     on the other strand, dimension d with dimension 10 - d.
         VOID   <- VOID   xor T(mirror(VECTOR))
         VECTOR <- VECTOR xor T(mirror(new VOID))            T(a)[d] = (NOT a[d+1]) AND a[d+2]
  2. A second mixing direction after theta, the density mix, inside each thruster:
         W[t][k] <- W[t][k] xor rot(W[t][k+1], 1) xor rot(W[t][k+7], 10)
     A difference that slips through theta unchanged is still tripled here.
Round: theta, density mix, rho, pi (with the Mirror Bridge), mirror-pair, iota.
State 2,592 bits (one Rocket), rate 2,048, capacity 544, 24 rounds, 256-bit output.
"""
from __future__ import annotations

import hashlib

import numpy as np

import kai01 as H

U = np.uint32
ROUNDS = 24
DOMAIN = b"\x07"                      # differs from generation 1 so the two can never be confused


def density_mix(S):
    return S ^ H.rot(np.roll(S, -1, axis=2), 1) ^ H.rot(np.roll(S, -7, axis=2), 10)


def linear(S):
    return H.pi(H.rho(density_mix(H.theta(S))))


def _T9(a):
    r1 = ((a >> U(1)) | (a << U(8))) & U(511)
    r2 = ((a >> U(2)) | (a << U(7))) & U(511)
    return ~r1 & r2 & U(511)


def mirror_pair(S):
    v, c = S & U(511), S >> U(9)
    v = v ^ _T9(H.BR9[c]); c = c ^ _T9(H.BR9[v])
    return v | (c << U(9))


def permute(S, rounds: int = ROUNDS, start: int = 0):
    for r in range(start, start + rounds):
        S = mirror_pair(linear(S))
        S[:, 0, 0] ^= U(H.RC[r])
    return S


def kai01(data: bytes, rounds: int = ROUNDS, out: int = 32) -> bytes:
    p = bytearray(data) + DOMAIN
    while len(p) % H.RATE_BYTES: p += b"\x00"
    p[-1] |= 0x80
    S = np.zeros((1, 12, 12), dtype=U)
    for off in range(0, len(p), H.RATE_BYTES):
        S = permute(S ^ H._to_words(bytes(p[off:off + H.RATE_BYTES])), rounds)
    return H._to_bytes(S)[:out]


def dual_hash(data: bytes) -> bytes:
    """SHA3-256 over (SHA3-256(data) || KAI-01(data)): no weaker than SHA3-256 whatever happens to KAI-01."""
    return hashlib.sha3_256(b"KAI-01-g2-dual" + hashlib.sha3_256(data).digest() + kai01(data)).digest()


if __name__ == "__main__":
    for m in (b"", b"abc", b"\xa5" * 1000):
        print(len(m), kai01(m).hex())
    print("dual abc", dual_hash(b"abc").hex())
