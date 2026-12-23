"""
kai01_wsat.py — 2-round trail weight bound for KAI-01 generation 2 with CryptoMiniSat.

Each active box gets a sound lower bound on its exact weight, read from the exact tables:
  differential: 2 if its difference is one of the 45 weight-2 values, else 3 if one of the 162 weight-3
                values, else 4 (true weight >= 4)
  linear:       2 if one of the 90 weight-2 masks, else 4 (true weight >= 4)
Box-1 words use the reverse table (best input for that output); box-2 words use the forward table
after rho, pi and the Mirror Bridge are applied to them (position-dependent).
Query: is there a 2-round trail whose lower-bound weight is at most K?  UNSAT proves min weight > K.
"""
from __future__ import annotations

import time

import numpy as np
import pycryptosat
from pysat.card import CardEnc, EncType

import kai01 as H
import kai01_trails as KT
from kai01_xsat import Builder, idx

ALL = np.arange(1 << 18, dtype=np.int64)


def g_pos(t, k):
    """Value map of a word at pre-rho position (t, k) through rho, pi, Mirror Bridge (all 2^18 values)."""
    r = int(H.ROT[t, k])
    v = ((ALL << r) | (ALL >> (18 - r))) & H.MASK if r else ALL.copy()
    if H.ODD[k, (t + k) % 12]:
        v = H.BR9[v >> 9].astype(np.int64) | (H.BR9[v & 511].astype(np.int64) << 9)
    return v


def level_sets(table, mapping, levels):
    """For each threshold level, the set of word values (pre-mapping) whose table weight is <= level."""
    w = table[mapping]
    return [np.nonzero((w <= lv) & (ALL != 0))[0] for lv in levels]


def add_word_weight(B, bits, sets, steps):
    """Return literals whose count is a lower bound on this word's weight.
    sets[i]: values allowed to stay at or below level i; steps[i]: extra weight once above level i."""
    a = B.new(1)[0]
    B.clauses.append([-a] + bits)
    for b in bits:
        B.clauses.append([-b, a])
    lits = [a, a]                                   # base weight 2 when active (copied below)
    for S, step in zip(sets, steps):
        e = B.new(1)[0]
        eqs = []
        for d in S.tolist():
            q = B.new(1)[0]
            eqs.append(q)
            for j in range(18):
                B.clauses.append([-q, bits[j] if (d >> j) & 1 else -bits[j]])
        # word == 0, or word in S, or e
        zero = B.new(1)[0]
        for b in bits:
            B.clauses.append([-zero, -b])
        B.clauses.append([e, zero] + eqs)
        lits += [e] * step
    return lits


def build(mode):
    B = Builder()
    x = B.new(2592)
    B.clauses.append([x[idx(0, 0, 0)]])
    y = B.build_M(x, mode)
    if mode == "diff":
        rev, fwd, levels, steps = KT.DIFF_REV, KT.DIFF_FWD, [2, 3], [1, 1]
        x_table, y_table = rev, fwd            # x = box-1 output (reverse), y -> box-2 input (forward, mapped)
        x_map = lambda t, k: ALL
        y_map = g_pos
    else:
        rev, fwd, levels, steps = KT.LIN_REV, KT.LIN_FWD, [2], [2]
        x_table, y_table = fwd, rev            # x -> box-2 input mask (forward, mapped), y = v0 box-1 output (reverse)
        x_map = g_pos
        y_map = lambda t, k: ALL
    lits = []
    for t in range(12):
        for k in range(12):
            w = t * 12 + k
            lits += add_word_weight(B, x[w * 18:(w + 1) * 18], level_sets(x_table, x_map(t, k), levels), steps)
            lits += add_word_weight(B, y[w * 18:(w + 1) * 18], level_sets(y_table, y_map(t, k), levels), steps)
    # make every counted position a distinct variable (copies), so the counter sees each one
    counted = []
    for l in lits:
        c = B.new(1)[0]
        B.clauses += [[-c, l], [c, -l]]
        counted.append(c)
    return B, counted, x, y


def query(mode, K, threads=2):
    B, counted, x, y = build(mode)
    card = CardEnc.atmost(lits=counted, bound=K, top_id=B.n, encoding=EncType.seqcounter)
    s = pycryptosat.Solver(threads=threads)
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
    return True, dt, {"x": [1 if sol[i] else 0 for i in x], "y": [1 if sol[i] else 0 for i in y],
                      "bound": sum(1 for i in counted if sol[i])}


def _solve(B, counted, K, extra_clauses=(), threads=2):
    card = CardEnc.atmost(lits=counted, bound=K, top_id=B.n, encoding=EncType.seqcounter)
    s = pycryptosat.Solver(threads=threads)
    for c in list(B.clauses) + list(extra_clauses) + card.clauses:
        s.add_clause(c)
    for vs, rhs in B.xors:
        s.add_xor_clause(vs, rhs)
    t0 = time.time()
    sat, sol = s.solve()
    if sat is None:
        raise RuntimeError('solver interrupted: no answer')
    return sat, time.time() - t0, sol


def parity_bits(B):
    return [v for row in B.P for v in row] + [v for row in B.Q for v in row]


def query_kernel(mode, K, threads=2):
    """Weighted query restricted to the theta kernel (all row and column parities zero)."""
    B, counted, x, y = build(mode)
    extra = [[-v] for v in parity_bits(B)]
    sat, dt, sol = _solve(B, counted, K, extra, threads)
    if not sat:
        return False, dt, None
    return True, dt, {"x": [1 if sol[i] else 0 for i in x], "bound": sum(1 for i in counted if sol[i])}


def query_nonkernel_active(mode, K, threads=2):
    """Activity-only query outside the theta kernel: is there a 2-round trail with <= K active boxes
    and at least one nonzero row or column parity?"""
    from kai01_xsat import build as xbuild
    B, counted, v = xbuild(mode, 2)
    extra = [parity_bits(B)]
    sat, dt, sol = _solve(B, counted, K, extra, threads)
    if not sat:
        return False, dt, None
    return True, dt, {"x": [1 if sol[i] else 0 for i in v["x0"]], "count": sum(1 for i in counted if sol[i])}
