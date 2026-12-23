#!/usr/bin/env python3
"""
kai01_tests.py — first attacks on KAI-01 generation 1 (December 6, 2026). Seed 20261206.
Gate 1 diffusion · Gate 2 differential and linear · Gate 3 algebraic degree · Gate 4 reduced-round collisions.
These are the attacks one person can run in minutes. Passing them is necessary, nowhere near sufficient.
Usage: python kai01_tests.py [output_dir]
"""
import json, math, os, sys, time

import numpy as np

import kai01 as H

U = np.uint32
RATE_WORDS = 113                      # words that lie wholly inside the 2,048-bit rate
rng = np.random.default_rng(20261206)


def rand_states(n):
    S = np.zeros((n, 144), dtype=U)
    S[:, :RATE_WORDS] = rng.integers(0, 1 << 18, size=(n, RATE_WORDS), dtype=np.uint32)
    return S.reshape(n, 12, 12)


def one_round(S, r):
    return H.permute(S, 1, start=r)


def bit_state(positions):             # one state per row, with the listed bit positions set
    D = np.zeros((len(positions), 144), dtype=U)
    for i, ps in enumerate(positions):
        for p in ps: D[i, p // 18] ^= U(1 << (p % 18))
    return D.reshape(-1, 12, 12)


def popcount(D):
    x = D.reshape(D.shape[0], -1).astype(np.uint32)
    return sum(((x >> U(b)) & U(1)).sum(axis=1) for b in range(18))


def digest_equal(A, B):
    a, b = A.reshape(A.shape[0], -1), B.reshape(B.shape[0], -1)
    return (a[:, :14] == b[:, :14]).all(axis=1) & (((a[:, 14] ^ b[:, 14]) & U(15)) == 0)


def main(outdir):
    t0 = time.time(); R = {"design": {"state_bits": 2592, "rate_bits": 2048, "capacity_bits": 544, "rounds": H.ROUNDS, "output_bits": 256}}

    # ---------------- Gate 1: diffusion
    N, RMAX = 16384, 8
    base = [rand_states(N)]
    for r in range(RMAX): base.append(one_round(base[-1].copy(), r))
    in_bits = rng.choice(RATE_WORDS * 18, size=24, replace=False)
    never = np.zeros(RMAX, dtype=np.int64); maxbias = np.zeros(RMAX); meanflip = np.zeros(RMAX)
    for p in in_bits:
        S = base[0].copy(); S.reshape(N, 144)[:, p // 18] ^= U(1 << (p % 18))
        for r in range(RMAX):
            S = one_round(S, r); D = (S ^ base[r + 1]).reshape(N, 144)
            cnt = np.stack([((D >> U(b)) & U(1)).sum(axis=0) for b in range(18)], axis=1).reshape(-1) / N
            never[r] += int((cnt == 0).sum()); maxbias[r] = max(maxbias[r], float(np.abs(cnt - .5).max())); meanflip[r] += cnt.mean() / len(in_bits)
    noise = 4.4 * 0.5 / math.sqrt(N)
    R["gate1_diffusion"] = {"samples": N, "input_bits_tested": len(in_bits), "expected_max_bias_from_noise_alone": round(noise, 4),
                            "by_round": [{"round": r + 1, "mean_share_of_output_bits_flipped": round(float(meanflip[r]), 4),
                                          "output_bits_never_affected": int(never[r]), "largest_bias_from_one_half": round(float(maxbias[r]), 4)} for r in range(RMAX)]}
    R["gate1_diffusion"]["first_round_every_output_bit_depends_on_every_tested_input_bit"] = int(np.argmax(never == 0)) + 1
    R["gate1_diffusion"]["first_round_bias_within_noise"] = next((r + 1 for r in range(RMAX) if maxbias[r] <= noise * 1.15), None)

    # ---------------- Gate 2a: the nonlinear box (chi on 9 bits)
    x = np.arange(512, dtype=U); cx = H._chi9(x)
    ddt = np.zeros((512, 512), dtype=np.int32)
    for a in range(1, 512): np.add.at(ddt[a], (cx ^ H._chi9(x ^ U(a))).astype(np.int64), 1)
    par = np.array([bin(i).count("1") & 1 for i in range(512)])
    walsh = 0
    for bm in range(1, 512):
        f = 1 - 2 * par[(cx & U(bm)).astype(np.int64)].astype(np.int64); h = f.copy(); step = 1
        while step < 512:
            for i in range(0, 512, 2 * step):
                u, v = h[i:i + step].copy(), h[i + step:i + 2 * step].copy(); h[i:i + step], h[i + step:i + 2 * step] = u + v, u - v
            step *= 2
        walsh = max(walsh, int(np.abs(h).max()))
    R["gate2a_chi_box"] = {"max_differential_probability": f"{int(ddt[1:].max())}/512", "max_linear_correlation": f"{walsh}/512"}
    WT = np.zeros(512); BEST = np.zeros(512, dtype=U)
    for a in range(1, 512):
        m = ddt[a].max(); WT[a] = -math.log2(m / 512)
        cands = np.nonzero(ddt[a] == m)[0]; BEST[a] = cands[np.argmin([bin(int(c)).count("1") for c in cands])]

    # ---------------- Gate 2b: lowest-weight differential trails found (greedy; an upper bound on the true minimum)
    def trails(starts, rounds):
        D = bit_state(starts); w = np.zeros(len(starts)); out = []
        for _ in range(rounds):
            D = H.linear(D); v, c = (D & U(511)).astype(np.int64), (D >> U(9)).astype(np.int64)
            w += WT[v].reshape(len(starts), -1).sum(axis=1) + WT[c].reshape(len(starts), -1).sum(axis=1)
            D = BEST[v] | (BEST[c] << U(9)); out.append(w.copy())
        return out
    singles = [[p] for p in range(2592)]
    rect = []
    for _ in range(6000):                               # theta-kernel states: 4 bits on a rectangle cancel both parities
        t1, t2 = rng.choice(12, 2, replace=False); k1, k2 = rng.choice(12, 2, replace=False); b = int(rng.integers(18))
        rect.append([18 * (12 * t + k) + b for t in (t1, t2) for k in (k1, k2)])
    pairs = [[18 * w + int(i), 18 * w + int(j)] for w in rng.integers(0, 144, 4000) for i, j in [rng.choice(18, 2, replace=False)]]
    fam = {"single bit": singles, "4-bit theta-kernel rectangle": rect, "2 bits in one word": pairs}
    tw = {name: trails(st, 6) for name, st in fam.items()}
    R["gate2b_trails"] = {"note": "weight w means probability 2^-w; greedy search, so the true minimum may be lower",
                          "starts_tried": {k: len(v) for k, v in fam.items()},
                          "lowest_weight_found_by_rounds": [{"rounds": r + 1, **{name: int(tw[name][r].min()) for name in fam}} for r in range(6)]}

    # ---------------- Gate 4: practical collision search on reduced rounds (difference in the message block, equal 256-bit digest)
    NM = 4096; M = rand_states(NM); FM = [M]
    for r in range(4): FM.append(one_round(FM[-1].copy(), r))
    cand = []
    for name, st in fam.items():
        ok = [i for i, s in enumerate(st) if all(p < RATE_WORDS * 18 for p in s)]
        for r in (1, 2, 3):
            order = np.argsort(tw[name][r][ok])[:120]; cand += [st[ok[i]] for i in order]
    cand += [[int(p)] for p in rng.choice(RATE_WORDS * 18, 300, replace=False)]
    cand = [list(c) for c in {tuple(sorted(c)) for c in cand}]
    best = [0] * 4; hits = [0] * 4
    for c in cand:
        S = M ^ bit_state([c])
        for r in range(4):
            S = one_round(S, r); n = int(digest_equal(S, FM[r + 1]).sum())
            best[r] = max(best[r], n); hits[r] += n > 0
    R["gate4_collisions"] = {"message_pairs_per_difference": NM, "differences_tried": len(cand),
                             "by_rounds": [{"rounds": r + 1, "best_collision_count": best[r], "differences_with_a_collision": hits[r]} for r in range(4)]}

    # ---------------- Gate 3: algebraic degree (cube sums over 16 message bits; zero sum = degree below 16)
    cube = []
    for r_ in range(7): cube.append([])
    for _ in range(4):
        pos = rng.choice(RATE_WORDS * 18, 16, replace=False); idx = np.arange(1 << 16, dtype=np.uint32)
        S = np.repeat(rand_states(1).reshape(1, 144), 1 << 16, axis=0)
        for j, p in enumerate(pos): S[:, p // 18] ^= ((idx >> U(j)) & U(1)) << U(p % 18)
        S = S.reshape(-1, 12, 12)
        for r in range(7):
            S = one_round(S, r); x_ = np.bitwise_xor.reduce(S.reshape(-1, 144), axis=0)
            cube[r].append(sum(bin(int(w)).count("1") for w in x_) / 2592)
    R["gate3_cube_dim16"] = [{"rounds": r + 1, "share_of_output_bits_with_nonzero_sum": [round(v, 3) for v in cube[r]]} for r in range(7)]

    # ---------------- sanity: full 24 rounds on counters, and test vectors
    n = 20000; S = np.zeros((n, 144), dtype=U); c = np.arange(n, dtype=np.uint32)
    S[:, 0] = c & U(H.MASK); S[:, 1] = c >> U(18); S[:, 2] = 6
    O = H.permute(S.reshape(n, 12, 12)).reshape(n, 144)[:, :14]
    ones = sum(int(((O >> U(b)) & U(1)).sum()) for b in range(18)) / (n * 14 * 18)
    R["full_rounds_sanity"] = {"inputs": n, "share_of_ones_in_output": round(ones, 5), "distinct_outputs": len({bytes(r_) for r_ in O.astype("<u4")})}
    t = time.time(); H.kai01(b"\xa5" * 51200); sp = 51.2 / (time.time() - t)
    R["test_vectors"] = {"empty": H.kai01(b"").hex(), "abc": H.kai01(b"abc").hex(), "1000 x 0xA5": H.kai01(b"\xa5" * 1000).hex(), "dual_hash(abc)": H.dual_hash(b"abc").hex()}
    R["speed_kB_per_s_numpy_reference"] = round(sp); R["runtime_s"] = round(time.time() - t0, 1)
    os.makedirs(outdir, exist_ok=True)
    json.dump(R, open(os.path.join(outdir, "kai01_results.json"), "w"), indent=1)
    print(json.dumps(R, indent=1))
    return R


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
