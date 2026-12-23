"""kai01_g2w.py - KAI-01 gen 2: exact box tables, weighted 2-round trail models (differential and
linear), linear activity model. Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026
Rebuilt Dec 7 2026. Weighted models use NO symmetry break: box weights depend on position
(rho amount, Mirror Bridge on odd squares), so translations and word rotations do not preserve weight."""
import time, os, numpy as np, pycryptosat
from pysat.card import CardEnc, EncType
from kai01_g2sat import idx, M, flat, rot, theta, dmix
U = np.uint32; MASK = (1 << 18) - 1
X9 = np.arange(512); ALL = np.arange(1 << 18, dtype=np.int64)
BR9 = np.array([int(f"{i:09b}"[::-1], 2) for i in range(512)], dtype=np.int64)
_n = np.arange(144).reshape(12, 12); ROT = (_n * (_n + 1) // 2) % 18
_a, _b = np.meshgrid(np.arange(12), np.arange(12), indexing="ij"); ODD = ((_a + _b) % 2 == 1)

def T9(a):
    r1 = ((a >> 1) | (a << 8)) & 511; r2 = ((a >> 2) | (a << 7)) & 511
    return (~r1) & r2 & 511
H = T9(BR9[X9])                                  # h(c) = T(B c)

def box(w):                                      # 18-bit mirror-pair box on int64 arrays
    v, c = w & 511, w >> 9
    v = v ^ H[c]; c = c ^ H[v]
    return v | (c << 9)

PAR = np.zeros(1 << 18, dtype=np.int8)
for i in range(18): PAR ^= ((ALL >> i) & 1).astype(np.int8)

# differential: A(d) = {h(x^d)^h(x)} is affine of size 2^R(d)
A_SETS = [np.unique(H[X9 ^ d] ^ H) for d in range(512)]
R = np.array([int(np.log2(len(s))) for s in A_SETS]); assert all(len(s) == 1 << R[d] for d, s in enumerate(A_SETS))
DFWD = np.zeros(1 << 18, dtype=np.int64); DREV = np.zeros(1 << 18, dtype=np.int64)
for d in range(512):
    best = R[X9[:, None] ^ A_SETS[d][None, :]].min(1)
    DFWD[X9 | (d << 9)] = R[d] + best             # input (dv, dc=d)
    DREV[d | (X9 << 9)] = R[d] + best             # output (dv'=d, dc')
DFWD[0] = DREV[0] = 0

# linear: corr((av,ac)->(bv,bc)) = W_bc(av^bv) * W_av(ac^bc),  W_m(u) = 2^-9 sum_x (-1)^(u.x ^ m.h(x))
P9 = PAR[:512]
WT = np.array([[((-1.0) ** (P9[u & X9] ^ P9[m & H])).sum() / 512 for u in range(512)] for m in range(512)])
with np.errstate(divide="ignore"):
    WL = np.where(np.abs(WT) > 1e-12, np.round(-2 * np.log2(np.abs(WT) + 1e-300), 9), np.inf)
MW = WL.min(1)
LFWD = np.full(1 << 18, np.inf); LREV = np.full(1 << 18, np.inf)
for av in range(512):
    LFWD[av | (X9 << 9)] = (MW[None, :] + WL[av][X9[:, None] ^ X9[None, :]]).min(1)
for bc in range(512):
    LREV[X9 | (bc << 9)] = (WL[bc][X9[:, None] ^ X9[None, :]] + MW[None, :]).min(1)
LFWD[0] = LREV[0] = 0

def g_pos(t, k):
    """value map of a word at pre-rho position (t,k) through rho, pi and the Mirror Bridge"""
    r = int(ROT[t, k]); v = ((ALL << r) | (ALL >> (18 - r))) & MASK if r else ALL.copy()
    if ODD[k, (t + k) % 12]: v = BR9[v >> 9] | (BR9[v & 511] << 9)
    return v

# ---- transposed linear layer (numpy) ----
def rotr(x, r): return rot(x, 18 - (r % 18))
def DT(S): return S ^ rotr(np.roll(S, 1, axis=2), 1) ^ rotr(np.roll(S, 7, axis=2), 10)
def thetaT(S):
    CP = np.bitwise_xor.reduce(S, axis=2); CQ = np.bitwise_xor.reduce(S, axis=1)
    eP = rotr(np.roll(CP, -1, axis=1), 1) ^ np.roll(CP, 1, axis=1)
    eQ = rotr(np.roll(CQ, -1, axis=1), 5) ^ rotr(np.roll(CQ, 1, axis=1), 11)
    return S ^ eP[:, :, None] ^ eQ[:, None, :]
def FT(S): return thetaT(DT(S))                 # transpose of F = D o theta

# ---- linear activity model: x = mask before D^T, y = theta^T(D^T x) = box-1 output mask ----
def build_lin():
    m = M(); x = m.new(2592)
    u = m.new(2592)
    for t in range(12):
        for k in range(12):
            for j in range(18): m.xeq([x[idx(t, k, j)], x[idx(t, k-1, j+1)], x[idx(t, k-7, j+10)]], u[idx(t, k, j)])
    CP = [m.new(18) for _ in range(12)]; CQ = [m.new(18) for _ in range(12)]
    for t in range(12):
        for j in range(18): m.xeq([u[idx(t, k, j)] for k in range(12)], CP[t][j])
    for k in range(12):
        for j in range(18): m.xeq([u[idx(t, k, j)] for t in range(12)], CQ[k][j])
    eP = [m.new(18) for _ in range(12)]; eQ = [m.new(18) for _ in range(12)]
    for t in range(12):
        for j in range(18): m.xeq([CP[(t+1) % 12][(j+1) % 18], CP[(t-1) % 12][j]], eP[t][j])
    for k in range(12):
        for j in range(18): m.xeq([CQ[(k+1) % 12][(j+5) % 18], CQ[(k-1) % 12][(j+11) % 18]], eQ[k][j])
    y = m.new(2592)
    for t in range(12):
        for k in range(12):
            for j in range(18): m.xeq([u[idx(t, k, j)], eP[t][j], eQ[k][j]], y[idx(t, k, j)])
    ax = [m.act(x[w*18:(w+1)*18]) for w in range(144)]
    ay = [m.act(y[w*18:(w+1)*18]) for w in range(144)]
    m.v = dict(x=x, u=u, y=y, CP=CP, CQ=CQ, eP=eP, eQ=eQ, ax=ax, ay=ay)
    return m

def lin_case(m, case):
    v = m.v; c = []
    if case == "A1": c.append([v["eQ"][0][0]])
    elif case == "A2": c += [[-q] for q in flat(v["eQ"])]; c.append([v["eP"][0][0]])
    elif case == "B":
        c += [[-q] for q in flat(v["eQ"]) + flat(v["eP"])]
        c.append(flat(v["CP"]) + flat(v["CQ"])); c.append([v["x"][0]])
    elif case == "all": c.append([v["x"][0]])
    return c

def run(m, lits, K, extra, threads=2):
    card = CardEnc.atmost(lits=lits, bound=K, top_id=m.n, encoding=EncType.seqcounter)
    s = pycryptosat.Solver(threads=threads)
    for c in list(m.cl) + list(extra) + card.clauses: s.add_clause(c)
    for vs, r in m.xo: s.add_xor_clause(vs, r)
    t0 = time.time(); sat, sol = s.solve(); dt = time.time() - t0
    if sat is None: raise RuntimeError("solver interrupted: no answer")
    return sat, dt, sol

# ---- weighted 2-round model ----
def word_weight_lits(m, bits, table, vmap, levels):
    """literals whose count is a lower bound on the box weight of this word:
    levels L0 < L1 < ... < Lcap; weight >= L0 if active, + (L_{i+1}-L_i) if table > L_i."""
    a = m.act(bits); lits = [a] * levels[0]
    w = table[vmap]
    zero = m.new(1)[0]
    for b in bits: m.cl.append([-zero, -b])
    for lo, hi in zip(levels[:-1], levels[1:]):
        S = np.nonzero((w <= lo) & (ALL != 0))[0]
        e = m.new(1)[0]; eqs = []
        for d in S.tolist():
            q = m.new(1)[0]; eqs.append(q)
            for j in range(18): m.cl.append([-q, bits[j] if (d >> j) & 1 else -bits[j]])
        m.cl.append([e, zero] + eqs)
        lits += [e] * (hi - lo)
    return lits

def build_weighted(mode, kernel=True):
    from kai01_g2sat import build
    if mode == "diff":
        m = build(); xt, xm, yt, ym, lv = DREV, (lambda t, k: ALL), DFWD, g_pos, [2, 3, 4]
        par = flat(m.v["P"]) + flat(m.v["Q"])
    else:
        m = build_lin(); xt, xm, yt, ym, lv = LFWD, g_pos, LREV, (lambda t, k: ALL), [2, 4]
        par = flat(m.v["CP"]) + flat(m.v["CQ"])
    x, y = m.v["x"], m.v["y"]
    lits = []
    for t in range(12):
        for k in range(12):
            w = t * 12 + k
            lits += word_weight_lits(m, x[w*18:(w+1)*18], xt, xm(t, k), lv)
            lits += word_weight_lits(m, y[w*18:(w+1)*18], yt, ym(t, k), lv)
    counted = []
    for l in lits:
        c = m.new(1)[0]; m.cl += [[-c, l], [c, -l]]; counted.append(c)
    extra = [list(x)]                               # nonzero trail; no symmetry break
    if kernel: extra += [[-p] for p in par]
    return m, counted, extra
