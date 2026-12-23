"""kai01_g2sat.py - 2-round differential activity model for KAI-01 gen 2 (rebuilt Dec 7 2026).
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026
bit j of word (t,k) = ((12t+k)*18 + j). x = box-1 output difference; y = D(theta(x)).
rho, pi and the Mirror Bridge only move bits, so active words of y = active words of L(x).
Cases: A1 dQ != 0 (symmetry: dQ[0] bit 0 set); A2 dQ = 0, dP != 0 (dP[0] bit 0 set);
B dP = dQ = 0 outside the kernel; K inside the kernel; all = no restriction."""
import time, numpy as np, pycryptosat
from pysat.card import CardEnc, EncType
U = np.uint32; MASK = (1 << 18) - 1

def rot(x, r):
    r %= 18
    return x if r == 0 else ((x << U(r)) | (x >> U(18 - r))) & U(MASK)

def theta(S):
    P = np.bitwise_xor.reduce(S, axis=2); Q = np.bitwise_xor.reduce(S, axis=1)
    dP = rot(np.roll(P, 1, axis=1), 1) ^ np.roll(P, -1, axis=1)
    dQ = rot(np.roll(Q, 1, axis=1), 5) ^ rot(np.roll(Q, -1, axis=1), 11)
    return S ^ dP[:, :, None] ^ dQ[:, None, :]

def dmix(S):
    return S ^ rot(np.roll(S, -1, axis=2), 1) ^ rot(np.roll(S, -7, axis=2), 10)

def idx(t, k, j): return ((t % 12) * 12 + (k % 12)) * 18 + (j % 18)

class M:
    def __init__(s): s.n = 0; s.cl = []; s.xo = []
    def new(s, c):
        a = s.n + 1; s.n += c; return list(range(a, a + c))
    def xeq(s, terms, out): s.xo.append((terms + [out], False))
    def act(s, bits):
        a = s.new(1)[0]; s.cl.append([-a] + bits)
        for b in bits: s.cl.append([-b, a])
        return a

def build():
    m = M(); x = m.new(2592)
    P = [m.new(18) for _ in range(12)]; Q = [m.new(18) for _ in range(12)]
    for t in range(12):
        for j in range(18): m.xeq([x[idx(t, k, j)] for k in range(12)], P[t][j])
    for k in range(12):
        for j in range(18): m.xeq([x[idx(t, k, j)] for t in range(12)], Q[k][j])
    dP = [m.new(18) for _ in range(12)]; dQ = [m.new(18) for _ in range(12)]
    for t in range(12):
        for j in range(18): m.xeq([P[(t-1) % 12][(j-1) % 18], P[(t+1) % 12][j]], dP[t][j])
    for k in range(12):
        for j in range(18): m.xeq([Q[(k-1) % 12][(j-5) % 18], Q[(k+1) % 12][(j-11) % 18]], dQ[k][j])
    z = m.new(2592)
    for t in range(12):
        for k in range(12):
            for j in range(18): m.xeq([x[idx(t, k, j)], dP[t][j], dQ[k][j]], z[idx(t, k, j)])
    y = m.new(2592)
    for t in range(12):
        for k in range(12):
            for j in range(18): m.xeq([z[idx(t, k, j)], z[idx(t, k+1, j-1)], z[idx(t, k+7, j-10)]], y[idx(t, k, j)])
    ax = [m.act(x[w*18:(w+1)*18]) for w in range(144)]
    ay = [m.act(y[w*18:(w+1)*18]) for w in range(144)]
    m.v = dict(x=x, y=y, z=z, P=P, Q=Q, dP=dP, dQ=dQ, ax=ax, ay=ay)
    return m

flat = lambda A: [v for r in A for v in r]

def case_clauses(m, case):
    v = m.v; c = []
    if case == "A1":
        c.append([v["dQ"][0][0]])
    elif case == "A2":
        c += [[-q] for q in flat(v["dQ"])]; c.append([v["dP"][0][0]])
    elif case == "B":
        c += [[-q] for q in flat(v["dQ"]) + flat(v["dP"])]
        c.append(flat(v["P"]) + flat(v["Q"])); c.append([v["x"][0]])
    elif case == "K":
        c += [[-q] for q in flat(v["P"]) + flat(v["Q"])]; c.append([v["x"][0]])
    elif case == "all":
        c.append([v["x"][0]])
    return c

def solve(case, K, threads=1, extra=(), time_limit=None):
    """extra: clauses over the numbering of build() (deterministic, so a separate build() gives the same ids)."""
    m = build(); cl = m.cl + case_clauses(m, case) + list(extra)
    card = CardEnc.atmost(lits=m.v["ax"] + m.v["ay"], bound=K, top_id=m.n, encoding=EncType.seqcounter)
    kw = dict(threads=threads)
    if time_limit: kw["time_limit"] = time_limit
    s = pycryptosat.Solver(**kw)
    for c in cl + card.clauses: s.add_clause(c)
    for vs, r in m.xo: s.add_xor_clause(vs, r)
    t0 = time.time(); sat, sol = s.solve(); dt = time.time() - t0
    if sat is None: return None, dt, None
    if not sat: return False, dt, None
    g = lambda vs: [1 if sol[i] else 0 for i in vs]
    return True, dt, {k: g(vs) if isinstance(vs[0], int) else [g(r) for r in vs] for k, vs in m.v.items()}
