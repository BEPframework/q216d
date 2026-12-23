"""kai01_g3sat.py - 3-round active-box model for KAI-01 gen 2 (differential). Dec 8 2026.
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026
x0 = box-1 output, y0 = D(theta(x0)); after rho, pi, Mirror Bridge the word at pre-rho (t,k) sits at
(k, t+k) and enters box 2; box-2 output x1 is active exactly where its input is; y1 = D(theta(x1)).
Active boxes: round 1 = |x0|, round 2 = |y0|, round 3 = |y1|. Activity-only, so the one-bit
symmetry break (x0 word (0,0) bit 0) is valid."""
import time, numpy as np, pycryptosat
from pysat.card import CardEnc, EncType
from kai01_g2sat import idx, M

def layer(m, x):
    P = [m.new(18) for _ in range(12)]; Q = [m.new(18) for _ in range(12)]
    for t in range(12):
        for j in range(18): m.xeq([x[idx(t, k, j)] for k in range(12)], P[t][j])
    for k in range(12):
        for j in range(18): m.xeq([x[idx(t, k, j)] for t in range(12)], Q[k][j])
    z = m.new(2592)
    for t in range(12):
        for k in range(12):
            for j in range(18):
                m.xeq([x[idx(t, k, j)], P[(t-1) % 12][(j-1) % 18], P[(t+1) % 12][j],
                       Q[(k-1) % 12][(j-5) % 18], Q[(k+1) % 12][(j-11) % 18]], z[idx(t, k, j)])
    y = m.new(2592)
    for t in range(12):
        for k in range(12):
            for j in range(18): m.xeq([z[idx(t, k, j)], z[idx(t, k+1, j-1)], z[idx(t, k+7, j-10)]], y[idx(t, k, j)])
    return y, P, Q

def build3():
    m = M(); x0 = m.new(2592); m.cl.append([x0[0]])
    y0, P0, Q0 = layer(m, x0)
    ax0 = [m.act(x0[w*18:(w+1)*18]) for w in range(144)]
    ay0 = [m.act(y0[w*18:(w+1)*18]) for w in range(144)]
    x1 = m.new(2592)
    ax1 = [m.act(x1[w*18:(w+1)*18]) for w in range(144)]
    for t in range(12):
        for k in range(12):
            a, b = ax1[k * 12 + (t + k) % 12], ay0[t * 12 + k]
            m.cl += [[-a, b], [a, -b]]
    y1, P1, Q1 = layer(m, x1)
    ay1 = [m.act(y1[w*18:(w+1)*18]) for w in range(144)]
    m.v = dict(x0=x0, y0=y0, x1=x1, y1=y1, ax0=ax0, ay0=ay0, ax1=ax1, ay1=ay1, P0=P0, Q0=Q0, P1=P1, Q1=Q1)
    m.counted = ax0 + ay0 + ay1
    return m

def solve3(K, threads=1, extra=()):
    m = build3()
    card = CardEnc.atmost(lits=m.counted, bound=K, top_id=m.n, encoding=EncType.seqcounter)
    s = pycryptosat.Solver(threads=threads)
    for c in list(m.cl) + list(extra) + card.clauses: s.add_clause(c)
    for vs, r in m.xo: s.add_xor_clause(vs, r)
    t0 = time.time(); sat, sol = s.solve(); dt = time.time() - t0
    if sat is None: raise RuntimeError("solver interrupted: no answer")
    if not sat: return False, dt, None
    g = lambda vs: [1 if sol[i] else 0 for i in vs]
    return True, dt, {k: g(v) for k, v in m.v.items() if isinstance(v[0], int)}
