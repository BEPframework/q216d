#!/usr/bin/env python3
"""
kai01_linear_study.py — which linear layer should KAI-01 generation 2 use?  (December 6, 2026)

Counting convention (the one used for SHA-3): an r-round trail has r nonlinear layers with r-1 linear
layers between them. Weight w means probability 2^-w.

Candidates, all followed by rho and pi (with the Mirror Bridge) and the mirror-pair nonlinear step:
  A  parity theta of generation 1
  C  parity theta, then a density mix   W[t][k] ^= rot(W[t][k+1], 1) ^ rot(W[t][k+7], 10)
  E  density mix, then a thruster mix   W[t][k] ^= rot(W[t+1][k], 7) ^ rot(W[t+4][k], 13)   (no theta)
The mix constants are the first invertible ones in a fixed search order (find_taps); the values above
are what that search returns.

For each candidate: full rank, then lowest-weight trails over 2, 3 and 4 rounds starting from every
state in several structured families (round 1 exact, later rounds greedy: an upper bound on the minimum),
then quick regression checks (diffusion, algebraic degree, reduced-round collisions, speed).
Usage: python kai01_linear_study.py [output_dir]
"""
import json, math, os, sys, time

import numpy as np

import kai01 as H
import kai01g2 as G

U = np.uint32
RW = 113


def mix(S, axis, taps):
    (s1, r1), (s2, r2) = taps
    return S ^ H.rot(np.roll(S, -s1, axis=axis), r1) ^ H.rot(np.roll(S, -s2, axis=axis), r2)


def find_taps(axis, order):
    """First 3-term mix along one axis that is invertible (rank 216 on one line of 12 words)."""
    basis = np.zeros((216, 12, 12), dtype=U)
    for i in range(216):
        if axis == 2: basis[i, 0, i // 18] = 1 << (i % 18)
        else: basis[i, i // 18, 0] = 1 << (i % 18)
    for taps in order:
        img = mix(basis, axis, taps); line = img[:, 0, :] if axis == 2 else img[:, :, 0]
        rows = [sum(int(w) << (18 * j) for j, w in enumerate(r_)) for r_ in line]; r = 0
        for bit in range(216):
            piv = next((i for i in range(r, 216) if (rows[i] >> bit) & 1), None)
            if piv is None: continue
            rows[r], rows[piv] = rows[piv], rows[r]
            for i in range(216):
                if i != r and (rows[i] >> bit) & 1: rows[i] ^= rows[r]
            r += 1
        if r == 216: return taps
    raise RuntimeError("no invertible mix found")


TAPS_M = find_taps(2, [((1, a), (s, b)) for s in (5, 7, 4, 2, 3) for a in (3, 1, 5, 7) for b in (10, 8, 11, 13, 4)])
TAPS_N = find_taps(1, [((1, a), (s, b)) for s in (4, 7, 5, 2, 3) for a in (7, 5, 1, 11) for b in (13, 2, 8, 16, 4)])
def M(S): return mix(S, 2, TAPS_M)      # density mix, inside each thruster
def N(S): return mix(S, 1, TAPS_N)      # thruster mix, inside each density


LIN = {"A": lambda S: H.pi(H.rho(H.theta(S))),
       "C": lambda S: H.pi(H.rho(M(H.theta(S)))),
       "E": lambda S: H.pi(H.rho(N(M(S))))}
LABEL = {"A": "parity theta (generation 1)", "C": "parity theta + density mix", "E": "density mix + thruster mix, no theta"}


def bit_state(positions):
    D = np.zeros((len(positions), 144), dtype=U)
    for i, ps in enumerate(positions):
        for p in ps: D[i, p // 18] ^= U(1 << (p % 18))
    return D.reshape(-1, 12, 12)


def weight(D):
    x = D.reshape(D.shape[0], -1)
    return sum(((x >> U(b)) & U(1)).sum(axis=1) for b in range(18))


def rank_of(L):
    basis = np.zeros((2592, 144), dtype=U)
    for i in range(2592): basis[i, i // 18] = 1 << (i % 18)
    img = L(basis.reshape(2592, 12, 12)).reshape(2592, 144)
    rows = []
    for i in range(2592):
        x = 0
        for j, w in enumerate(img[i]): x |= int(w) << (18 * j)
        rows.append(x)
    r = 0
    for bit in range(2592):
        piv = next((i for i in range(r, 2592) if (rows[i] >> bit) & 1), None)
        if piv is None: continue
        rows[r], rows[piv] = rows[piv], rows[r]
        for i in range(2592):
            if i != r and (rows[i] >> bit) & 1: rows[i] ^= rows[r]
        r += 1
    return r


def main(outdir):
    t0 = time.time(); R = {}; rng = np.random.default_rng(20261206)
    # ---- exact difference tables for the mirror-pair box
    x = np.arange(512, dtype=U); Tx = G.T9(x); BR = H.BR9.astype(np.int64)
    pop = np.array([bin(i).count("1") for i in range(512)])
    ddt = np.zeros((512, 512), dtype=np.int32)
    for a in range(512): np.add.at(ddt[a], (Tx ^ G.T9(x ^ U(a))).astype(np.int64), 1)
    WT = np.array([-math.log2(ddt[a].max() / 512) for a in range(512)])
    BESTMIN = np.zeros(512, dtype=np.int64); TAB = np.zeros((512, 512)); CH1 = np.zeros((512, 512), dtype=np.int64)
    V = np.arange(512)
    for a in range(512):
        outs = np.nonzero(ddt[a])[0]; BESTMIN[a] = outs[np.argmin(pop[outs])]
        cand = V[:, None] ^ outs[None, :]; cost = WT[BR[cand]]
        idx = np.argmin(cost * 100 + pop[cand], axis=1)
        CH1[a] = cand[V, idx]; TAB[a] = cost[V, idx]

    def fwd(D):                                    # exact minimum weight of the layer; greedy choice of output
        v, c = (D & U(511)).astype(np.int64), (D >> U(9)).astype(np.int64); mc = BR[c]
        w = WT[mc] + TAB[mc, v]; v2 = CH1[mc, v]; c2 = c ^ BESTMIN[BR[v2]]
        return (v2 | (c2 << 9)).astype(U), w.reshape(D.shape[0], -1).sum(axis=1)

    allw = np.arange(1 << 18, dtype=U).reshape(-1, 1, 1); img = G.nl_mirror(allw).reshape(-1).astype(np.int64)
    inv = np.empty(1 << 18, dtype=np.int64); inv[img] = np.arange(1 << 18); ar = np.arange(1 << 18)
    rcache = {0: 0.0}
    def rev_w(val):                                # exact minimum weight of a box producing output difference `val`
        if val not in rcache:
            rcache[val] = 18 - math.log2(np.bincount(inv ^ inv[ar ^ val], minlength=1 << 18).max())
        return rcache[val]
    def rev_weight(D):
        vals = D.reshape(-1).astype(np.int64); uq, back = np.unique(vals, return_inverse=True)
        return np.array([rev_w(int(u)) for u in uq])[back].reshape(D.shape[0], -1).sum(axis=1)

    # ---- families of round-1 output differences
    P = lambda t, k, b: 18 * (12 * (t % 12) + (k % 12)) + (b % 18)
    fam = {"single bit": [[p] for p in range(2592)],
           "2 bits in one word": [[18 * w + i, 18 * w + j] for w in range(144) for i in range(18) for j in range(i + 1, 18)],
           "2 bits, same thruster, same position": [[P(t, k1, b), P(t, k2, b)] for t in range(12) for k1 in range(12) for k2 in range(k1 + 1, 12) for b in range(18)],
           "2 bits, same density, same position": [[P(t1, k, b), P(t2, k, b)] for k in range(12) for t1 in range(12) for t2 in range(t1 + 1, 12) for b in range(18)],
           "4-bit rectangle (all 78,408)": [[P(t1, k1, b), P(t1, k2, b), P(t2, k1, b), P(t2, k2, b)] for t1 in range(12) for t2 in range(t1 + 1, 12) for k1 in range(12) for k2 in range(k1 + 1, 12) for b in range(18)],
           "3-bit density-mix pattern": [[P(t, k, b), P(t, k + TAPS_M[0][0], b + TAPS_M[0][1]), P(t, k + TAPS_M[1][0], b + TAPS_M[1][1])] for t in range(12) for k in range(12) for b in range(18)],
           "3-bit thruster-mix pattern": [[P(t, k, b), P(t + TAPS_N[0][0], k, b + TAPS_N[0][1]), P(t + TAPS_N[1][0], k, b + TAPS_N[1][1])] for t in range(12) for k in range(12) for b in range(18)]}
    R["mix_taps"] = {"density (shift, rotation)": TAPS_M, "thruster (shift, rotation)": TAPS_N}; print("taps", R["mix_taps"])
    hexs = []
    for _ in range(60000):
        t = rng.choice(12, 3, replace=False); k = rng.choice(12, 3, replace=False); b = int(rng.integers(18))
        hexs.append([P(t[0], k[0], b), P(t[0], k[1], b), P(t[1], k[1], b), P(t[1], k[2], b), P(t[2], k[2], b), P(t[2], k[0], b)])
    fam["6-bit hexagon (60,000 sampled)"] = hexs

    for key, L in LIN.items():
        out = {"linear_layer": LABEL[key], "rank": rank_of(L)}
        one = bit_state([[p] for p in range(0, 2592, 7)])
        out["bits_changed_by_one_input_bit"] = [int(weight(L(one)).min()), int(weight(L(one)).max())]
        if out["rank"] != 2592:
            R[key] = out; print(key, out); continue
        best = {}; tot = {r: 10**9 for r in (2, 3, 4)}
        for name, st in fam.items():
            mn = {2: 10**9, 3: 10**9, 4: 10**9}
            for off in range(0, len(st), 30000):
                D = bit_state(st[off:off + 30000]); w = rev_weight(D)
                for r in (2, 3, 4):
                    D, dw = fwd(L(D)); w = w + dw; mn[r] = min(mn[r], float(w.min()))
            best[name] = {f"{r} rounds": int(round(mn[r])) for r in mn}
            for r in mn: tot[r] = min(tot[r], mn[r])
        out["lowest_trail_weight_found_by_family"] = best
        out["lowest_trail_weight_found"] = {f"{r} rounds": int(round(tot[r])) for r in tot}

        # regression checks with the full round (mirror-pair nonlinear step)
        def perm(S, rounds, start=0):
            for r in range(start, start + rounds):
                S = G.nl_mirror(L(S)); S[:, 0, 0] ^= U(H.RC[r])
            return S
        def rand_states(n):
            S = np.zeros((n, 144), dtype=U); S[:, :RW] = rng.integers(0, 1 << 18, size=(n, RW), dtype=np.uint32); return S.reshape(n, 12, 12)
        Nn = 4096; base = [rand_states(Nn)]
        for r in range(6): base.append(perm(base[-1].copy(), 1, r))
        never = np.zeros(6, dtype=np.int64); bias = np.zeros(6)
        for p in rng.choice(RW * 18, 12, replace=False):
            S = base[0].copy(); S.reshape(Nn, 144)[:, p // 18] ^= U(1 << (p % 18))
            for r in range(6):
                S = perm(S, 1, r); Dd = (S ^ base[r + 1]).reshape(Nn, 144)
                cnt = np.stack([((Dd >> U(b)) & U(1)).sum(axis=0) for b in range(18)], axis=1).reshape(-1) / Nn
                never[r] += int((cnt == 0).sum()); bias[r] = max(bias[r], float(np.abs(cnt - .5).max()))
        noise = 4.2 * .5 / math.sqrt(Nn)
        out["first_round_fully_mixed"] = next((r + 1 for r in range(6) if never[r] == 0 and bias[r] < noise * 1.2), None)
        cube = [[] for _ in range(5)]
        for _ in range(2):
            pos = rng.choice(RW * 18, 16, replace=False); idx = np.arange(1 << 16, dtype=np.uint32)
            S = np.repeat(rand_states(1).reshape(1, 144), 1 << 16, axis=0)
            for j, p in enumerate(pos): S[:, p // 18] ^= ((idx >> U(j)) & U(1)) << U(p % 18)
            S = S.reshape(-1, 12, 12)
            for r in range(5):
                S = perm(S, 1, r); xs = np.bitwise_xor.reduce(S.reshape(-1, 144), axis=0)
                cube[r].append(sum(bin(int(w)).count("1") for w in xs) / 2592)
        out["first_round_degree_at_least_16"] = next((r + 1 for r in range(5) if min(cube[r]) > 0), None)
        NM = 2048; Mm = rand_states(NM); FM = [Mm]
        for r in range(4): FM.append(perm(FM[-1].copy(), 1, r))
        rate = lambda s: all(p < RW * 18 for p in s)
        cand = [s for s in fam["4-bit rectangle (all 78,408)"] if rate(s)]; cand = [cand[i] for i in rng.choice(len(cand), 400, replace=False)]
        cand += [[int(p)] for p in rng.choice(RW * 18, 300, replace=False)]
        bestc = [0] * 4
        for c in cand:
            S = Mm ^ bit_state([c])
            for r in range(4):
                S = perm(S, 1, r); a, b = S.reshape(NM, -1), FM[r + 1].reshape(NM, -1)
                bestc[r] = max(bestc[r], int(((a[:, :14] == b[:, :14]).all(axis=1) & (((a[:, 14] ^ b[:, 14]) & U(15)) == 0)).sum()))
        out["best_collision_count_of_2048_by_rounds"] = bestc
        S = rand_states(2000); t = time.time(); perm(S, 24); out["relative_time_per_permutation"] = round(time.time() - t, 3)
        R[key] = out; print(key, json.dumps(out, indent=1))
    R["reference_SHA3"] = "Keccak-f[1600]: proven minimum trail weight 8 over 2 rounds and 32 over 3 rounds (Daemen and Van Assche 2012; Mella, Daemen and Van Assche 2017)"
    R["runtime_s"] = round(time.time() - t0, 1)
    os.makedirs(outdir, exist_ok=True); json.dump(R, open(os.path.join(outdir, "kai01_linear_study.json"), "w"), indent=1)
    print("runtime", R["runtime_s"])
    return R


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
