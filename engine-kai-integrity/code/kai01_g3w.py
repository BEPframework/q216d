"""kai01_g3w.py - 3-round differential weight model with an EXACT middle box. Dec 8 2026.
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026
Box: v' = v ^ h(c), c' = c ^ h(v'), h(x) = T(Bx), T(a)_i = (not a_{i+1}) and a_{i+2}, B = bit reversal (i -> 8-i).
Transition (dv,dc) -> (dv',dc') is possible iff dv'^dv in A(dc) and dc'^dc in A(dv'); weight R(dc) + R(dv').
a in A(d)  <=>  exists y (9 free bits):  a_i = e_{i+2} ^ e_{i+1}e_{i+2} ^ e_{i+2}y_{i+1} ^ e_{i+1}y_{i+2},  e = B d.
R(w) is counted exactly (compact encoding, v2). Boxes 1 and 3: sound lower bound from DREV / DFWD (levels 2,3,4).
No symmetry break (weights depend on position). Run single-threaded: 4 threads ran out of memory in the VM.
Checked Dec 8: membership 300/300, bit-position map 144/144, box minimum weight 20/20; compact R count 61/61."""
import time, json, numpy as np, pycryptosat
from pysat.card import ITotalizer
import kai01_g2w as W, kai01_g3sat as G3

RMAX = int(W.R.max())

def and_(m, a, b):
    p = m.new(1)[0]; m.cl += [[-p, a], [-p, b], [p, -a, -b]]; return p

def in_A(m, a, d):
    """constrain 9-bit a in A(d)"""
    e = [d[8 - i] for i in range(9)]
    y = m.new(9)
    for i in range(9):
        e1, e2 = e[(i + 1) % 9], e[(i + 2) % 9]
        m.xo.append(([a[i], e2, and_(m, e1, e2), and_(m, e2, y[(i + 1) % 9]), and_(m, e1, y[(i + 2) % 9])], False))

def r_lits(m, w):
    """literals whose count is >= R(w) for a 9-bit word w, with equality when the solver minimises.
    Compact form: shared equality indicators q_v for values with R(v) <= 5; levels 6 and 7 written directly."""
    nz = m.new(1)[0]; m.cl.append([-nz] + w)                     # nz may be true only if w != 0 ...
    for j in range(9): m.cl.append([nz, -w[j]])                   # ... and must be true if w != 0
    low = [v for v in range(1, 512) if W.R[v] <= 5]
    q = {}
    for v in low:
        qv = m.new(1)[0]; q[v] = qv
        for j in range(9): m.cl.append([-qv, w[j] if (v >> j) & 1 else -w[j]])
    lits = [nz, nz]                                               # R >= 2 for every nonzero word
    for l in range(2, RMAX):
        e = m.new(1)[0]
        if l <= 5:
            m.cl.append([e, -nz] + [q[v] for v in low if W.R[v] <= l])
        else:
            for v in np.nonzero(W.R > l)[0].tolist():
                m.cl.append([e] + [(-w[j] if (v >> j) & 1 else w[j]) for j in range(9)])
        lits.append(e)
    return lits

def exact_box(m, din, dout):
    dv, dc, ov, oc = din[:9], din[9:], dout[:9], dout[9:]
    a = m.new(9)
    for i in range(9): m.xo.append(([a[i], ov[i], dv[i]], False))
    in_A(m, a, dc)
    b = m.new(9)
    for i in range(9): m.xo.append(([b[i], oc[i], dc[i]], False))
    in_A(m, b, ov)
    return r_lits(m, dc) + r_lits(m, ov)

def gpos_bits(t, k):
    """bit j of the pre-rho word at (t,k) lands at bit gpos_bits(t,k)[j] of the box-2 input"""
    r = int(W.ROT[t, k]); out = [(j + r) % 18 for j in range(18)]
    if W.ODD[k, (t + k) % 12]: out = [17 - j for j in out]
    return out

def build():
    m = G3.build3()
    x0, y0, x1, y1 = m.v["x0"], m.v["y0"], m.v["x1"], m.v["y1"]
    m.cl.remove([x0[0]])
    ALL = W.ALL; lits = []
    for t in range(12):
        for k in range(12):
            w = t * 12 + k
            lits += W.word_weight_lits(m, x0[w*18:(w+1)*18], W.DREV, ALL, [2, 3, 4])
            lits += W.word_weight_lits(m, y1[w*18:(w+1)*18], W.DFWD, W.g_pos(t, k), [2, 3, 4])
            gb = gpos_bits(t, k); src = y0[w*18:(w+1)*18]
            din = [None] * 18
            for j in range(18): din[gb[j]] = src[j]
            w1 = k * 12 + (t + k) % 12
            lits += exact_box(m, din, x1[w1*18:(w1+1)*18])
    counted = []
    for l in lits:
        c = m.new(1)[0]; m.cl += [[-c, l], [c, -l]]; counted.append(c)
    return m, counted, [list(x0)]

def words(b): return ((np.array(b, dtype=np.int64).reshape(144, 18) << np.arange(18)).sum(1)).reshape(12, 12)
_A = [set(s.tolist()) for s in W.A_SETS]
def box_w(din, dout):
    dv, dc, ov, oc = din & 511, din >> 9, dout & 511, dout >> 9
    return int(W.R[dc] + W.R[ov]) if ((dv ^ ov) in _A[dc] and (dc ^ oc) in _A[ov]) else None

def exact3(X0, X1):
    Y0 = W.dmix(W.theta(X0[None].astype(np.uint32)))[0].astype(np.int64)
    Y1 = W.dmix(W.theta(X1[None].astype(np.uint32)))[0].astype(np.int64)
    w = sum(int(W.DREV[X0[t, k]]) for t in range(12) for k in range(12))
    for t in range(12):
        for k in range(12):
            din = int(W.g_pos(t, k)[Y0[t, k]]); dout = int(X1[k, (t + k) % 12])
            if din or dout:
                b = box_w(din, dout)
                if b is None: return None
                w += b
    return w + sum(int(W.DFWD[W.g_pos(t, k)[Y1[t, k]]]) for t in range(12) for k in range(12))

def descend(K0, log, threads=1):
    m, counted, extra = build()
    tot = ITotalizer(lits=counted, ubound=K0 + 1, top_id=m.n)
    s = pycryptosat.Solver(threads=threads)
    for c in list(m.cl) + extra + tot.cnf.clauses: s.add_clause(c)
    for vs, r in m.xo: s.add_xor_clause(vs, r)
    K, best, bx, blocks, t0 = K0, None, None, 0, time.time()
    while True:
        sat, sol = s.solve(assumptions=[-tot.rhs[K]])
        if sat is None: raise RuntimeError("interrupted")
        if not sat:
            res = dict(proven_min_gt=K, best=best, blocks=blocks, seconds=round(time.time() - t0, 1), trail=bx)
            json.dump(res, open(log, "w")); return res
        x0b = [1 if sol[i] else 0 for i in m.v["x0"]]; x1b = [1 if sol[i] else 0 for i in m.v["x1"]]
        E = exact3(words(x0b), words(x1b))
        if E is None: raise RuntimeError("exact box model produced an impossible transition")
        if E <= K:
            best, bx = E, {"x0": words(x0b).tolist(), "x1": words(x1b).tolist()}; K = E - 1
            print(f"[{time.time()-t0:7.1f}s] found exact {E} -> K={K}", flush=True)
            json.dump(dict(best=best, K=K, trail=bx), open(log + ".partial", "w"))
        else:
            s.add_clause([(-v if b else v) for v, b in zip(m.v["x0"] + m.v["x1"], x0b + x1b)]); blocks += 1
            if blocks % 10 == 0: print(f"[{time.time()-t0:7.1f}s] blocked {blocks} (last exact {E})", flush=True)
