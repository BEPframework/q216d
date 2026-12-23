"""
kai01_trails.py — exact trail bounds for KAI-01 generation 2
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

Counting convention (as for SHA-3): an r-round trail has r nonlinear layers with r - 1 linear
layers L between them.  Weight w means probability (or squared correlation) 2^-w.

The 18-bit box ("mirror-pair") is a two-step Feistel:
    v' = v ^ T(B c)        c' = c ^ T(B v')        T(a)[d] = (not a[d+1]) and a[d+2],  B = BR9
Differential: DP = 2^-(R(dc) + R(dv'))   (two independent quadratic half-steps, exact).
Linear:       corr = W_{bc}(av ^ bv) * W_{av}(ac ^ bc),  W_m(u) = 2^-9 sum_x (-1)^(u.x ^ m.T(Bx))  (exact).

Activity: rho, pi and the Mirror Bridge only move bits inside a word and move words, so the
number of active words of L(x) equals that of D(theta(x)); for masks, of theta^T(D^T(x')).
"""
from __future__ import annotations

import numpy as np

import kai01 as H
import kai01_gen2 as G

U = np.uint32
BR9 = H.BR9.astype(np.int64)
X9 = np.arange(512)


def T9(a):
    r1 = ((a >> 1) | (a << 8)) & 511
    r2 = ((a >> 2) | (a << 7)) & 511
    return (~r1) & r2 & 511


TB = T9(BR9[X9])                                          # x -> T(B x), 512 entries

# ---------------- differential half-step tables ----------------
# A[d] = set of output differences of x -> T(Bx) for input difference d; R[d] = log2 |A[d]|
A_SETS = [np.unique(TB[X9 ^ d] ^ TB) for d in range(512)]
R = np.array([int(np.log2(len(s))) for s in A_SETS])
assert all(len(s) == 1 << R[d] for d, s in enumerate(A_SETS))   # affine spaces


def _box_diff_tables():
    fwd = np.full(1 << 18, 10 ** 6, dtype=np.int64)       # input (dv | dc<<9) -> min weight
    rev = np.full(1 << 18, 10 ** 6, dtype=np.int64)       # output (dv' | dc'<<9) -> min weight
    for d in range(512):
        xs = A_SETS[d]
        # fwd with dc = d: R(d) + min_{x in A(d)} R(dv ^ x)
        best = R[X9[:, None] ^ xs[None, :]].min(1)
        fwd[X9 | (d << 9)] = R[d] + best
        # rev with dv' = d: R(d) + min_{x in A(d)} R(dc' ^ x)
        rev[d | (X9 << 9)] = R[d] + best
    return fwd, rev


DIFF_FWD, DIFF_REV = _box_diff_tables()

# ---------------- linear half-step tables ----------------
def _walsh():
    Wt = np.zeros((512, 512))                              # Wt[m, u] = correlation
    signs = np.array([[(bin(u & x).count("1") & 1) for x in range(512)] for u in range(512)])
    for m in range(512):
        f = np.array([bin(m & int(TB[x])).count("1") & 1 for x in range(512)])
        Wt[m] = ((-1.0) ** (signs ^ f[None, :])).sum(1) / 512
    return Wt


WT = _walsh()
with np.errstate(divide="ignore"):
    WL = np.where(np.abs(WT) > 1e-12, -2 * np.log2(np.abs(WT) + 1e-300), np.inf)   # weight, squared corr
WL = np.round(WL, 9)
MW = WL.min(1)                                             # best weight for half-step mask m


def _box_lin_tables():
    fwd = np.full(1 << 18, np.inf)                          # input mask (av | ac<<9)
    rev = np.full(1 << 18, np.inf)                          # output mask (bv | bc<<9)
    for av in range(512):
        # fwd: min_{bc} MW(bc) + WL(av, ac ^ bc)
        fwd[av | (X9 << 9)] = (MW[None, :] + WL[av][X9[:, None] ^ X9[None, :]]).min(1)
    for bc in range(512):
        # rev: min_{av} WL(bc, av ^ bv) + MW(av)
        rev[X9 | (bc << 9)] = (WL[bc][X9[:, None] ^ X9[None, :]] + MW[None, :]).min(1)
    return fwd, rev


LIN_FWD, LIN_REV = _box_lin_tables()

# ---------------- linear layer as bit matrices ----------------
NB = 2592


def to_words(bits):
    """bits (N, 2592) 0/1 -> (N,12,12) words; bit j of word (t,k) = index (12t+k)*18 + j."""
    b = bits.reshape(-1, 144, 18).astype(np.int64)
    return (b << np.arange(18)).sum(2).reshape(-1, 12, 12).astype(U)


def to_bits(S):
    w = S.reshape(-1, 144).astype(np.int64)
    return ((w[:, :, None] >> np.arange(18)) & 1).reshape(-1, NB).astype(np.uint8)


def L_apply(S):
    return G.linear(S.astype(U))


def theta_T(S):
    S = S.astype(U)
    CP = np.bitwise_xor.reduce(S, axis=2)
    CQ = np.bitwise_xor.reduce(S, axis=1)
    eP = H.rot(np.roll(CP, -1, axis=1), 17) ^ np.roll(CP, 1, axis=1)          # rotr(C_P[t+1],1) ^ C_P[t-1]
    eQ = H.rot(np.roll(CQ, -1, axis=1), 13) ^ H.rot(np.roll(CQ, 1, axis=1), 7)  # rotr(.,5), rotr(.,11)
    return S ^ eP[:, :, None] ^ eQ[:, None, :]


def D_T(S):
    S = S.astype(U)
    return S ^ H.rot(np.roll(S, 1, axis=2), 17) ^ H.rot(np.roll(S, 7, axis=2), 8)


def rho_T(S):
    return ((S >> H.ROT) | (S << (U(18) - H.ROT))) & U(H.MASK)


def pi_T(S):
    # pi: out = mirror_on_odd( in[PI_T, PI_K] ).  Mirror is an involution and a bit permutation.
    S = S.astype(U)
    m = H.BR9[S >> U(9)] | (H.BR9[S & U(511)] << U(9))
    S = np.where(H.ODD, m, S)
    out = np.zeros_like(S)
    out[:, H.PI_T, H.PI_K] = S
    return out


def LT_apply(S):
    return theta_T(D_T(rho_T(pi_T(S))))                    # L^T = theta^T D^T rho^T pi^T


def active(S):
    return (S.reshape(S.shape[0], -1) != 0).sum(1)


def diff_weight_2r(b):
    """b: (12,12) words = output difference of the round-1 box. Exact best 2-round weight through b."""
    b = b.reshape(1, 12, 12).astype(np.int64)
    a1 = L_apply(b.astype(U)).astype(np.int64)
    return int(DIFF_REV[b.ravel()].sum() + DIFF_FWD[a1.ravel()].sum())


def lin_weight_2r(c):
    """c: (12,12) mask at the input of the round-2 box. Exact best 2-round linear weight through c."""
    c = c.reshape(1, 12, 12).astype(U)
    v0 = LT_apply(c).astype(np.int64)
    return float(LIN_REV[v0.ravel()].sum() + LIN_FWD[c.astype(np.int64).ravel()].sum())
