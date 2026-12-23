"""
kai01_split.py — case split for the 2-round differential activity bound outside the theta kernel.

theta adds dP[t] to every word of thruster t and dQ[k] to every word of density k, with
  dP[t]_j = P[t-1]_{j-1} ^ P[t+1]_j,   dQ[k]_j = Q[k-1]_{j-5} ^ Q[k+1]_{j-11}.
Cases (together they cover every b with P or Q nonzero):
  B : dP = 0 and dQ = 0        (theta acts as the identity although parities are nonzero)
  A1: dQ != 0
  A2: dQ = 0 and dP != 0
"""
from __future__ import annotations

import time

import pycryptosat
from pysat.card import CardEnc, EncType

from kai01_xsat import build, idx


def query(case, K, threads=2, time_limit=None):
    B, counted, v = build("diff", 2)
    P, Q = B.P, B.Q
    dP = [[B.new(1)[0] for j in range(18)] for t in range(12)]
    dQ = [[B.new(1)[0] for j in range(18)] for k in range(12)]
    for t in range(12):
        for j in range(18):
            B.xor_eq([P[(t - 1) % 12][(j - 1) % 18], P[(t + 1) % 12][j]], dP[t][j])
    for k in range(12):
        for j in range(18):
            B.xor_eq([Q[(k - 1) % 12][(j - 5) % 18], Q[(k + 1) % 12][(j - 11) % 18]], dQ[k][j])
    flat = lambda M: [x for row in M for x in row]
    extra = []
    if case == "B":
        extra += [[-x] for x in flat(dP) + flat(dQ)]
        extra.append(flat(P) + flat(Q))                        # not in the kernel
    elif case == "A1":
        extra.append(flat(dQ))
    elif case == "A2":
        extra += [[-x] for x in flat(dQ)]
        extra.append(flat(dP))
    card = CardEnc.atmost(lits=counted, bound=K, top_id=B.n, encoding=EncType.seqcounter)
    kw = {"threads": threads}
    if time_limit:
        kw["time_limit"] = time_limit
    s = pycryptosat.Solver(**kw)
    for c in B.clauses + extra + card.clauses:
        s.add_clause(c)
    for vs, rhs in B.xors:
        s.add_xor_clause(vs, rhs)
    t0 = time.time()
    sat, sol = s.solve()
    dt = time.time() - t0
    if sat is None:
        return None, dt, None
    if not sat:
        return False, dt, None
    return True, dt, {"x": [1 if sol[i] else 0 for i in v["x0"]], "count": sum(1 for i in counted if sol[i])}
