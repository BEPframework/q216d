#!/usr/bin/env python3
"""
kai01g2_tests.py — does doing the nonlinear step "as VOID and VECTOR" strengthen KAI-01?
Same gates, same seed (20261206), three variants side by side: gen1, pair, mirror-pair.
Usage: python kai01g2_tests.py [output_dir]
"""
import json, math, os, sys, time

import numpy as np

import kai01 as H
import kai01g2 as G

U = np.uint32
RW = 113
NAMES = ["gen1", "pair", "mirror-pair"]


def main(outdir):
    t0 = time.time(); R = {}
    x = np.arange(512, dtype=U); Tx = G.T9(x)
    ddt = np.zeros((512, 512), dtype=np.int32)
    for a in range(512): np.add.at(ddt[a], (Tx ^ G.T9(x ^ U(a))).astype(np.int64), 1)
    WT = np.array([-math.log2(ddt[a].max() / 512) for a in range(512)])
    BEST = np.zeros(512, dtype=np.int64)
    for a in range(512):
        cands = np.nonzero(ddt[a] == ddt[a].max())[0]; BEST[a] = cands[np.argmin([bin(int(c)).count("1") for c in cands])]
    BR = H.BR9.astype(np.int64)

    def diff_step(D, name):                      # most likely output difference of the nonlinear step, and its weight
        v, c = (D & U(511)).astype(np.int64), (D >> U(9)).astype(np.int64)
        if name == "gen1":
            w = WT[v] + WT[c]; v2, c2 = v ^ BEST[v], c ^ BEST[c]
        else:
            m = (lambda z: BR[z]) if name == "mirror-pair" else (lambda z: z)
            w = WT[m(c)]; v2 = v ^ BEST[m(c)]; w = w + WT[m(v2)]; c2 = c ^ BEST[m(v2)]
        return (v2 | (c2 << 9)).astype(U), w.reshape(D.shape[0], -1).sum(axis=1)

    def bit_state(positions):
        D = np.zeros((len(positions), 144), dtype=U)
        for i, ps in enumerate(positions):
            for p in ps: D[i, p // 18] ^= U(1 << (p % 18))
        return D.reshape(-1, 12, 12)

    for name in NAMES:
        rng = np.random.default_rng(20261206); f = G.VARIANTS[name]; out = {}
        step = lambda S, r: G.permute(S, 1, r, name)
        def rand_states(n):
            S = np.zeros((n, 144), dtype=U); S[:, :RW] = rng.integers(0, 1 << 18, size=(n, RW), dtype=np.uint32); return S.reshape(n, 12, 12)

        # the 18-bit box is a permutation; how unpredictable is it for sampled input differences?
        allw = np.arange(1 << 18, dtype=U).reshape(-1, 1, 1); img = f(allw).reshape(-1)
        out["box_is_permutation"] = len(np.unique(img)) == 1 << 18
        mx = 0
        for a in list(1 << np.arange(18)) + [int(v) for v in rng.integers(1, 1 << 18, 300)]:
            d = img ^ f(allw ^ U(a)).reshape(-1); mx = max(mx, int(np.bincount(d.astype(np.int64), minlength=1 << 18).max()))
        out["box_max_differential_probability_sampled"] = f"2^{math.log2(mx / (1 << 18)):.1f}"

        # Gate 1 diffusion
        N = 8192; base = [rand_states(N)]
        for r in range(6): base.append(step(base[-1].copy(), r))
        never = np.zeros(6, dtype=np.int64); bias = np.zeros(6); flip = np.zeros(6)
        bits = rng.choice(RW * 18, 16, replace=False)
        for p in bits:
            S = base[0].copy(); S.reshape(N, 144)[:, p // 18] ^= U(1 << (p % 18))
            for r in range(6):
                S = step(S, r); D = (S ^ base[r + 1]).reshape(N, 144)
                cnt = np.stack([((D >> U(b)) & U(1)).sum(axis=0) for b in range(18)], axis=1).reshape(-1) / N
                never[r] += int((cnt == 0).sum()); bias[r] = max(bias[r], float(np.abs(cnt - .5).max())); flip[r] += cnt.mean() / len(bits)
        out["diffusion"] = [{"round": r + 1, "flipped": round(float(flip[r]), 4), "never_affected": int(never[r]), "max_bias": round(float(bias[r]), 4)} for r in range(6)]
        out["diffusion_noise_level"] = round(4.3 * .5 / math.sqrt(N), 4)

        # Gate 3 algebraic degree: cube sums of dimension 4, 8, 16 (non-zero sum proves degree >= dimension)
        deg = {}
        for dim in (4, 8, 16):
            rows = [[] for _ in range(5)]
            for _ in range(3):
                pos = rng.choice(RW * 18, dim, replace=False); idx = np.arange(1 << dim, dtype=np.uint32)
                S = np.repeat(rand_states(1).reshape(1, 144), 1 << dim, axis=0)
                for j, p in enumerate(pos): S[:, p // 18] ^= ((idx >> U(j)) & U(1)) << U(p % 18)
                S = S.reshape(-1, 12, 12)
                for r in range(5):
                    S = step(S, r); xs = np.bitwise_xor.reduce(S.reshape(-1, 144), axis=0)
                    rows[r].append(sum(bin(int(w)).count("1") for w in xs) / 2592)
            deg[f"cube_{dim}"] = [round(float(np.mean(v)), 3) for v in rows]
        out["degree_share_nonzero_by_round"] = deg
        out["first_round_degree_at_least_16"] = next((r + 1 for r, v in enumerate(deg["cube_16"]) if v > 0), None)

        # Gate 2 trails (greedy, upper bounds)
        singles = [[p] for p in range(2592)]; rect = []
        for _ in range(6000):
            t1, t2 = rng.choice(12, 2, replace=False); k1, k2 = rng.choice(12, 2, replace=False); b = int(rng.integers(18))
            rect.append([18 * (12 * t + k) + b for t in (t1, t2) for k in (k1, k2)])
        tw = {}
        for fam, st in (("single bit", singles), ("kernel rectangle", rect)):
            D = bit_state(st); w = np.zeros(len(st)); tw[fam] = []
            for _ in range(4):
                D, dw = diff_step(H.linear(D), name); w += dw; tw[fam].append(w.copy())
        out["lowest_trail_weight_found"] = [{"rounds": r + 1, **{fam: int(tw[fam][r].min()) for fam in tw}} for r in range(4)]

        # Gate 4 collisions on reduced rounds
        NM = 4096; M = rand_states(NM); FM = [M]
        for r in range(4): FM.append(step(FM[-1].copy(), r))
        cand = []
        for fam, st in (("single bit", singles), ("kernel rectangle", rect)):
            ok = [i for i, s in enumerate(st) if all(p < RW * 18 for p in s)]
            for r in (0, 1, 2):
                wr = tw[fam][r][ok]; order = np.argsort(wr, kind="stable")[:150]; cand += [st[ok[i]] for i in order]
        cand += [[int(p)] for p in rng.choice(RW * 18, 200, replace=False)]
        cand = sorted({tuple(sorted(c)) for c in cand})
        best = [0] * 4; hits = [0] * 4
        for c in cand:
            S = M ^ bit_state([list(c)])
            for r in range(4):
                S = step(S, r); a, b = S.reshape(NM, -1), FM[r + 1].reshape(NM, -1)
                n = int(((a[:, :14] == b[:, :14]).all(axis=1) & (((a[:, 14] ^ b[:, 14]) & U(15)) == 0)).sum())
                best[r] = max(best[r], n); hits[r] += n > 0
        out["collisions"] = {"differences_tried": len(cand), "pairs_each": NM,
                             "by_rounds": [{"rounds": r + 1, "best_count": best[r], "differences_with_collision": hits[r]} for r in range(4)]}
        t = time.time(); G.kai01_g2(b"\xa5" * 25600, name); out["speed_kB_per_s"] = round(25.6 / (time.time() - t))
        out["vector_abc"] = G.kai01_g2(b"abc", name).hex()
        R[name] = out; print(name, json.dumps(out, indent=1))
    R["check_gen1_matches_kai01"] = G.kai01_g2(b"abc", "gen1") == H.kai01(b"abc")
    R["runtime_s"] = round(time.time() - t0, 1)
    os.makedirs(outdir, exist_ok=True); json.dump(R, open(os.path.join(outdir, "kai01g2_results.json"), "w"), indent=1)
    print("gen1 variant equals kai01.py:", R["check_gen1_matches_kai01"], "| runtime", R["runtime_s"])
    return R


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
