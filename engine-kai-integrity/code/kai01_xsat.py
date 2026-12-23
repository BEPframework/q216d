"""
kai01_xsat.py — minimum active boxes for KAI-01 generation 2 trails with CryptoMiniSat
(native XOR constraints with Gaussian elimination) and a sequential-counter cardinality bound.

Query: is there a trail with at most K active boxes?  UNSAT proves every trail has more than K.
Same model as kai01_sat.py (bit j of word (t, k) has index (12t + k)*18 + j).
"""
from __future__ import annotations

import time

import pycryptosat
from pysat.card import CardEnc, EncType


def idx(t, k, j):
    return ((t % 12) * 12 + (k % 12)) * 18 + (j % 18)


class Builder:
    def __init__(self):
        self.n = 0
        self.clauses = []
        self.xors = []

    def new(self, count):
        start = self.n + 1
        self.n += count
        return list(range(start, start + count))

    def xor_eq(self, terms, out):              # out = xor(terms)
        self.xors.append((terms + [out], False))

    def build_M(self, x, mode):
        if mode == "diff":
            P = [self.new(18) for _ in range(12)]
            Q = [self.new(18) for _ in range(12)]
            self.P, self.Q = P, Q
            for t in range(12):
                for j in range(18):
                    self.xor_eq([x[idx(t, k, j)] for k in range(12)], P[t][j])
            for k in range(12):
                for j in range(18):
                    self.xor_eq([x[idx(t, k, j)] for t in range(12)], Q[k][j])
            z = self.new(2592)
            for t in range(12):
                for k in range(12):
                    for j in range(18):
                        self.xor_eq([x[idx(t, k, j)], P[(t - 1) % 12][(j - 1) % 18], P[(t + 1) % 12][j],
                                     Q[(k - 1) % 12][(j - 5) % 18], Q[(k + 1) % 12][(j - 11) % 18]], z[idx(t, k, j)])
            y = self.new(2592)
            for t in range(12):
                for k in range(12):
                    for j in range(18):
                        self.xor_eq([z[idx(t, k, j)], z[idx(t, k + 1, j - 1)], z[idx(t, k + 7, j - 10)]], y[idx(t, k, j)])
            return y
        u = self.new(2592)
        for t in range(12):
            for k in range(12):
                for j in range(18):
                    self.xor_eq([x[idx(t, k, j)], x[idx(t, k - 1, j + 1)], x[idx(t, k - 7, j + 10)]], u[idx(t, k, j)])
        CP = [self.new(18) for _ in range(12)]
        CQ = [self.new(18) for _ in range(12)]
        self.P, self.Q = CP, CQ
        for t in range(12):
            for j in range(18):
                self.xor_eq([u[idx(t, k, j)] for k in range(12)], CP[t][j])
        for k in range(12):
            for j in range(18):
                self.xor_eq([u[idx(t, k, j)] for t in range(12)], CQ[k][j])
        y = self.new(2592)
        for t in range(12):
            for k in range(12):
                for j in range(18):
                    self.xor_eq([u[idx(t, k, j)], CP[(t + 1) % 12][(j + 1) % 18], CP[(t - 1) % 12][j],
                                 CQ[(k + 1) % 12][(j + 5) % 18], CQ[(k - 1) % 12][(j + 11) % 18]], y[idx(t, k, j)])
        return y

    def activity(self, bits):
        a = self.new(144)
        for w in range(144):
            bs = bits[w * 18:(w + 1) * 18]
            self.clauses.append([-a[w]] + bs)
            for b in bs:
                self.clauses.append([-b, a[w]])
        return a


def build(mode, rounds):
    B = Builder()
    x0 = B.new(2592)
    B.clauses.append([x0[idx(0, 0, 0)]])           # symmetry breaking (translations x bit rotations)
    y0 = B.build_M(x0, mode)
    ax0, ay0 = B.activity(x0), B.activity(y0)
    counted = ax0 + ay0
    v = {"x0": x0, "y0": y0, "ax0": ax0, "ay0": ay0}
    if rounds == 3:
        x1 = B.new(2592)
        ax1 = B.activity(x1)
        for t in range(12):
            for k in range(12):
                if mode == "diff":
                    a, b = ax1[(k % 12) * 12 + (t + k) % 12], ay0[t * 12 + k]
                else:
                    a, b = ax1[t * 12 + k], ay0[(k % 12) * 12 + (t + k) % 12]
                B.clauses += [[-a, b], [a, -b]]
        y1 = B.build_M(x1, mode)
        ay1 = B.activity(y1)
        counted = ax0 + ay0 + ay1
        v.update(x1=x1, y1=y1, ax1=ax1, ay1=ay1)
    return B, counted, v


def query(mode, rounds, K, threads=2, verbose=0):
    """Return (sat, seconds, solution dict of 0/1 lists or None)."""
    B, counted, v = build(mode, rounds)
    card = CardEnc.atmost(lits=counted, bound=K, top_id=B.n, encoding=EncType.seqcounter)
    s = pycryptosat.Solver(threads=threads, verbose=verbose)
    for c in B.clauses:
        s.add_clause(c)
    for c in card.clauses:
        s.add_clause(c)
    for vs, rhs in B.xors:
        s.add_xor_clause(vs, rhs)
    t0 = time.time()
    sat, sol = s.solve()
    if sat is None:
        raise RuntimeError('solver interrupted: no answer')
    dt = time.time() - t0
    if not sat:
        return False, dt, None
    get = lambda vs: [1 if sol[i] else 0 for i in vs]
    out = {k: get(vs) for k, vs in v.items()}
    out["count"] = sum(get(counted))
    return True, dt, out
