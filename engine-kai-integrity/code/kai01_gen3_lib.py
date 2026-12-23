"""KAI-01 gen 3 linear-layer candidates vs gen 2: invertibility, involution checks, fixed-space dimensions of L^n
(dim ker(L^n + I) over GF(2); smaller = fewer invariant subspaces) and reduced-round avalanche."""
import sys, json, itertools
import os as _os, sys as _sys
_HERE = _os.path.dirname(_os.path.abspath(__file__))
import numpy as np
import kai01 as H, kai01_gen2 as G
from gf2 import rank_gf2
U = np.uint32; N = 2592

def dmix(r1, r2, s1=1, s2=7):
    return lambda S: S ^ H.rot(np.roll(S, -s1, axis=2), r1) ^ H.rot(np.roll(S, -s2, axis=2), r2)

def theta_odd(S):
    """theta whose column term skips word k=0 of every thruster: row parity no longer cancels, so not an involution."""
    P = np.bitwise_xor.reduce(S, axis=2); Q = np.bitwise_xor.reduce(S, axis=1)
    dP = H.rot(np.roll(P, 1, axis=1), 1) ^ np.roll(P, -1, axis=1)
    dQ = H.rot(np.roll(Q, 1, axis=1), 5) ^ H.rot(np.roll(Q, -1, axis=1), 11)
    T = S ^ dQ[:, None, :]
    T[:, :, 1:] ^= dP[:, :, None]
    return T

def basis():
    B = np.zeros((N, 144), dtype=U)
    for i in range(N): B[i, i // 18] = 1 << (i % 18)
    return B.reshape(N, 12, 12)

def to_bits(S):
    f = S.reshape(len(S), -1)
    return np.stack([(f >> U(b)) & U(1) for b in range(18)], axis=2).reshape(len(S), N).astype(np.uint8)

def matrix(f):
    return to_bits(f(basis())).T.astype(np.float32)       # column i = image of basis i

def gf2_mul(A, B): return np.mod(A @ B, 2).astype(np.float32)

def fixed_dims(M, ns=(1, 2, 3, 4, 6, 8, 12, 24)):
    out = {}; P = np.eye(N, dtype=np.float32); cur = 0
    for n in range(1, max(ns) + 1):
        P = gf2_mul(M, P)
        if n in ns: out[n] = N - rank_gf2((P + np.eye(N, dtype=np.float32)) % 2)
    return out

def is_involution(f):
    S = np.random.default_rng(1).integers(0, 1 << 18, (64, 12, 12), dtype=U); return bool(np.array_equal(f(f(S)), S))


def theta_b(S, a=(3, 0), b=(7, 13)):
    P = np.bitwise_xor.reduce(S, axis=2); Q = np.bitwise_xor.reduce(S, axis=1)
    dP = H.rot(np.roll(P, 1, axis=1), a[0]) ^ H.rot(np.roll(P, -1, axis=1), a[1])
    dQ = H.rot(np.roll(Q, 1, axis=1), b[0]) ^ H.rot(np.roll(Q, -1, axis=1), b[1])
    return S ^ dP[:, :, None] ^ dQ[:, None, :]
def theta_twice(S): return theta_b(H.theta(S))
def theta_skiprow(S):
    P = np.bitwise_xor.reduce(S, axis=2); Q = np.bitwise_xor.reduce(S, axis=1)
    dP = H.rot(np.roll(P, 1, axis=1), 1) ^ np.roll(P, -1, axis=1)
    dQ = H.rot(np.roll(Q, 1, axis=1), 5) ^ H.rot(np.roll(Q, -1, axis=1), 11)
    T = S ^ dP[:, :, None]; T[:, 1:, :] ^= dQ[:, None, :]; return T
def pi_plain(S): return S[:, H.PI_T, H.PI_K]

def bitperm(perm):
    def f(x):
        y = np.zeros_like(x)
        for src, dst in enumerate(perm): y |= ((x >> U(src)) & U(1)) << U(dst)
        return y
    return f
mirror_perm = [17 - b for b in range(18)]   # pole swap + dimension reversal = full 18-bit reversal
def pi_with(f):
    def p(S):
        S = S[:, H.PI_T, H.PI_K]; return np.where(H.ODD, f(S), S)
    return p
# sanity: the mirror permutation reproduces H.pi
S = np.random.default_rng(3).integers(0, 1 << 18, (8, 12, 12), dtype=U)
real = H.pi(S); mine = pi_with(bitperm(mirror_perm))(S)
print('mirror bridge as a bit permutation reproduces pi:', bool(np.array_equal(real, mine)))

def theta_p11(S):
    """Row parity over 11 of the 12 words (odd count), added to all 12."""
    P = np.bitwise_xor.reduce(S[:, :, :11], axis=2); Q = np.bitwise_xor.reduce(S, axis=1)
    dP = H.rot(np.roll(P, 1, axis=1), 1) ^ np.roll(P, -1, axis=1)
    dQ = H.rot(np.roll(Q, 1, axis=1), 5) ^ H.rot(np.roll(Q, -1, axis=1), 11)
    return S ^ dP[:, :, None] ^ dQ[:, None, :]

def theta_alt(S):
    """Column term added with rotation 0 to even words and rotation 1 to odd words."""
    P = np.bitwise_xor.reduce(S, axis=2); Q = np.bitwise_xor.reduce(S, axis=1)
    dP = H.rot(np.roll(P, 1, axis=1), 1) ^ np.roll(P, -1, axis=1)
    dQ = H.rot(np.roll(Q, 1, axis=1), 5) ^ H.rot(np.roll(Q, -1, axis=1), 11)
    T = S ^ dQ[:, None, :]; T[:, :, 0::2] ^= dP[:, :, None]; T[:, :, 1::2] ^= H.rot(dP, 1)[:, :, None]; return T
