"""
kai01g2.py — KAI-01 generation 2 candidates: the nonlinear step done "as VOID and VECTOR"
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026  EXPERIMENTAL, not reviewed.

Generation 1's nonlinear step (chi) works inside each pole: VOID bits only ever multiply VOID bits.
Here each strand is transformed by the OTHER strand, in two half-steps:

    VOID   <- VOID   xor  T(partner VECTOR)
    VECTOR <- VECTOR xor  T(partner new VOID)          T(a)[d] = (NOT a[d+1]) AND a[d+2]

Each half-step is its own inverse given the other strand, so the box is always a permutation.
  "pair"         partner of dimension d is dimension d on the other strand
  "mirror-pair"  partner of dimension d is dimension 10 - d on the other strand: the Q216D pairing
                 VOID-R(d) <-> VECTOR-R(10 - d), with dimension 5 its own partner
Everything else (theta, rho, pi with the Mirror Bridge, iota, the sponge) is generation 1 unchanged.
"""
from __future__ import annotations

import numpy as np

import kai01 as H

U = np.uint32


def T9(a):
    r1 = ((a >> U(1)) | (a << U(8))) & U(511)
    r2 = ((a >> U(2)) | (a << U(7))) & U(511)
    return ~r1 & r2 & U(511)


def nl_gen1(S):
    v, c = S & U(511), S >> U(9)
    return (v ^ T9(v)) | ((c ^ T9(c)) << U(9))


def nl_pair(S):
    v, c = S & U(511), S >> U(9)
    v = v ^ T9(c); c = c ^ T9(v)
    return v | (c << U(9))


def nl_mirror(S):
    v, c = S & U(511), S >> U(9)
    v = v ^ T9(H.BR9[c]); c = c ^ T9(H.BR9[v])
    return v | (c << U(9))


VARIANTS = {"gen1": nl_gen1, "pair": nl_pair, "mirror-pair": nl_mirror}


def permute(S, rounds: int = H.ROUNDS, start: int = 0, variant: str = "mirror-pair"):
    f = VARIANTS[variant]
    for r in range(start, start + rounds):
        S = f(H.linear(S))
        S[:, 0, 0] ^= U(H.RC[r])
    return S


def kai01_g2(data: bytes, variant: str = "mirror-pair", rounds: int = H.ROUNDS, out: int = 32) -> bytes:
    p = bytearray(data) + b"\x06"
    while len(p) % H.RATE_BYTES: p += b"\x00"
    p[-1] |= 0x80
    S = np.zeros((1, 12, 12), dtype=U)
    for off in range(0, len(p), H.RATE_BYTES):
        S = permute(S ^ H._to_words(bytes(p[off:off + H.RATE_BYTES])), rounds, 0, variant)
    return H._to_bytes(S)[:out]
