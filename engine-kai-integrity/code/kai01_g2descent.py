"""kai01_g2descent.py - exact minimum 2-round trail weight inside the theta kernel, by descent.
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026
Query lb <= K (lb = sound per-box lower bound, see kai01_g2w); for each solution compute the exact
weight E. If E <= K: record it and set K = E - 1. If E > K: block that trail (it can never be
<= any later K). Stop at UNSAT: then min exact weight > K, and best found = K + 1. No symmetry break."""
import time, json, numpy as np, pycryptosat
from pysat.card import ITotalizer
import kai01_g2w as W

def words(bits):
    b = np.array(bits, dtype=np.int64).reshape(144, 18)
    return ((b << np.arange(18)).sum(1)).reshape(12, 12)

def exact(mode, X):
    if mode == "diff":
        Y = W.dmix(W.theta(X[None].astype(np.uint32)))[0].astype(np.int64)
        e1 = sum(W.DREV[X[t, k]] for t in range(12) for k in range(12))
        e2 = sum(W.DFWD[W.g_pos(t, k)[Y[t, k]]] for t in range(12) for k in range(12))
    else:
        Y = W.FT(X[None].astype(np.uint32))[0].astype(np.int64)
        e1 = sum(W.LFWD[W.g_pos(t, k)[X[t, k]]] for t in range(12) for k in range(12))
        e2 = sum(W.LREV[Y[t, k]] for t in range(12) for k in range(12))
    return float(e1 + e2), Y

def descend(mode, K0, log, threads=1, kernel=True):
    m, counted, extra = W.build_weighted(mode, kernel=kernel)
    tot = ITotalizer(lits=counted, ubound=K0 + 1, top_id=m.n)
    s = pycryptosat.Solver(threads=threads)
    for c in list(m.cl) + list(extra) + tot.cnf.clauses: s.add_clause(c)
    for vs, r in m.xo: s.add_xor_clause(vs, r)
    K, best, best_x, blocks, t0 = K0, None, None, 0, time.time()
    while True:
        sat, sol = s.solve(assumptions=[-tot.rhs[K]])
        if sat is None: raise RuntimeError("interrupted")
        if not sat:
            res = dict(mode=mode, kernel=kernel, proven_min_gt=K, best=best, blocks=blocks, seconds=round(time.time() - t0, 1),
                       best_x=None if best_x is None else best_x.tolist())
            json.dump(res, open(log, "w")); return res
        xb = [1 if sol[i] else 0 for i in m.v["x"]]
        X = words(xb); E, Y = exact(mode, X)
        if E <= K:
            best, best_x = E, X; K = int(np.ceil(E)) - 1
            print(f"[{time.time()-t0:7.1f}s] found exact {E} -> K={K}", flush=True)
        else:
            s.add_clause([(-v if b else v) for v, b in zip(m.v["x"], xb)]); blocks += 1
            if blocks % 25 == 0: print(f"[{time.time()-t0:7.1f}s] blocked {blocks} (last exact {E})", flush=True)
