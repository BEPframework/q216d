import os, json, time, hashlib, math
from math import isqrt
import numpy as np
import torch, torch.nn as nn

DEV = "cuda" if torch.cuda.is_available() else "cpu"
QUICK = os.environ.get("KAI_QUICK") == "1"          # tiny run, for testing the notebook itself
SCALE = 0.02 if QUICK else (1.0 if DEV == "cuda" else 0.1)
print("device:", DEV, "| scale:", SCALE, "| torch", torch.__version__, "| numpy", np.__version__)
RESULTS = {"device": DEV, "scale": SCALE, "torch": torch.__version__, "numpy": np.__version__}
def save():
    json.dump(RESULTS, open("kai01_kaggle_results.json", "w"), indent=1)

MASK = (1 << 18) - 1
RATE_BYTES, ROUNDS = 256, 24
U = np.uint32
_n = np.arange(144).reshape(12, 12)
ROT = ((_n * (_n + 1) // 2) % 18).astype(U)
_a, _b = np.meshgrid(np.arange(12), np.arange(12), indexing="ij")
PI_T, PI_K = (_b - _a) % 12, _a
ODD = ((_a + _b) % 2 == 1)
BR9 = np.array([int(f"{i:09b}"[::-1], 2) for i in range(512)], dtype=U)

def _phi_constants(n):
    bits = 18 * n
    frac = (isqrt(5 << (2 * bits)) - (1 << bits)) // 2
    return [(frac >> (18 * (n - 1 - i))) & MASK for i in range(n)]
RC = _phi_constants(64)

def rot(x, r):
    r %= 18
    return x if r == 0 else ((x << U(r)) | (x >> U(18 - r))) & U(MASK)
def theta(S):
    P = np.bitwise_xor.reduce(S, axis=2); Q = np.bitwise_xor.reduce(S, axis=1)
    dP = rot(np.roll(P, 1, axis=1), 1) ^ np.roll(P, -1, axis=1)
    dQ = rot(np.roll(Q, 1, axis=1), 5) ^ rot(np.roll(Q, -1, axis=1), 11)
    return S ^ dP[:, :, None] ^ dQ[:, None, :]
def density_mix(S):
    return S ^ rot(np.roll(S, -1, axis=2), 1) ^ rot(np.roll(S, -7, axis=2), 10)
def rho(S):
    return ((S << ROT) | (S >> (U(18) - ROT))) & U(MASK)
def pi(S):
    S = S[:, PI_T, PI_K]
    mirrored = BR9[S >> U(9)] | (BR9[S & U(511)] << U(9))
    return np.where(ODD, mirrored, S)
def _T9(a):
    r1 = ((a >> U(1)) | (a << U(8))) & U(511); r2 = ((a >> U(2)) | (a << U(7))) & U(511)
    return ~r1 & r2 & U(511)
def mirror_pair(S):
    v, c = S & U(511), S >> U(9)
    v = v ^ _T9(BR9[c]); c = c ^ _T9(BR9[v])
    return v | (c << U(9))
def permute(S, rounds=ROUNDS, start=0):
    for r in range(start, start + rounds):
        S = mirror_pair(pi(rho(density_mix(theta(S)))))
        S[:, 0, 0] ^= U(RC[r])
    return S
def _to_words(block):
    x = int.from_bytes(block, "little")
    return np.array([(x >> (18 * i)) & MASK for i in range(144)], dtype=U).reshape(1, 12, 12)
def _to_bytes(S):
    x = 0
    for i, w in enumerate(S.reshape(-1)): x |= int(w) << (18 * i)
    return x.to_bytes(324, "little")
def kai01(data, rounds=ROUNDS, out=32):
    p = bytearray(data) + b"\x07"
    while len(p) % RATE_BYTES: p += b"\x00"
    p[-1] |= 0x80
    S = np.zeros((1, 12, 12), dtype=U)
    for off in range(0, len(p), RATE_BYTES):
        S = permute(S ^ _to_words(bytes(p[off:off + RATE_BYTES])), rounds)
    return _to_bytes(S)[:out]
def dual_hash(data):
    return hashlib.sha3_256(b"KAI-01-g2-dual" + hashlib.sha3_256(data).digest() + kai01(data)).digest()

VECTORS = {
    "empty": (kai01(b"").hex(),             "276f6d9876c61ed90803d1c869368742731c7fc5235758094710473696ea04d2"),
    "abc":   (kai01(b"abc").hex(),          "1164c9ec09c875571050252a1a66043ccd55bfc7bda44fef73518bdfc0ee85ea"),
    "a5x1000": (kai01(b"\xa5" * 1000).hex(), "c5849740746f4a5b24ba259cd20a2757f452854efab2380dd2660ccdb61a2b21"),
    "dual_abc": (dual_hash(b"abc").hex(),   "cf3966efb4b05efce99d344645d4801fbdfef0818fa9ef00be1a7c1a74060160"),
}
ok = True
for k, (got, want) in VECTORS.items():
    print(f"{k:9s} {'MATCH' if got == want else 'MISMATCH'}  {got}")
    ok &= got == want
RESULTS["part1_vectors_match"] = bool(ok); save()
assert ok, "test vectors do not match: stop here and report this"

tROT  = torch.tensor(ROT.astype(np.int64), device=DEV)
tPI_T = torch.tensor(PI_T, device=DEV); tPI_K = torch.tensor(PI_K, device=DEV)
tODD  = torch.tensor(ODD, device=DEV)
tBR9  = torch.tensor(BR9.astype(np.int64), device=DEV)
tSH   = torch.arange(18, device=DEV)

def trot(x, r):
    r %= 18
    return x if r == 0 else ((x << r) | (x >> (18 - r))) & MASK
def txor_reduce(S, dim):
    out = S.select(dim, 0)
    for i in range(1, S.shape[dim]): out = out ^ S.select(dim, i)
    return out
def tT9(a):
    r1 = ((a >> 1) | (a << 8)) & 511; r2 = ((a >> 2) | (a << 7)) & 511
    return (r1 ^ 511) & r2
def tround(S, r):
    P, Q = txor_reduce(S, 2), txor_reduce(S, 1)
    dP = trot(torch.roll(P, 1, 1), 1) ^ torch.roll(P, -1, 1)
    dQ = trot(torch.roll(Q, 1, 1), 5) ^ trot(torch.roll(Q, -1, 1), 11)
    S = S ^ dP[:, :, None] ^ dQ[:, None, :]
    S = S ^ trot(torch.roll(S, -1, 2), 1) ^ trot(torch.roll(S, -7, 2), 10)
    S = ((S << tROT) | (S >> (18 - tROT))) & MASK
    S = S[:, tPI_T, tPI_K]
    S = torch.where(tODD, tBR9[S >> 9] | (tBR9[S & 511] << 9), S)
    v, c = S & 511, S >> 9
    v = v ^ tT9(tBR9[c]); c = c ^ tT9(tBR9[v])
    S = v | (c << 9)
    S[:, 0, 0] ^= RC[r]
    return S
def tpermute(S, rounds, start=0):
    for r in range(start, start + rounds): S = tround(S, r)
    return S
def tbits(S, nwords=144):
    """(N,12,12) words -> (N, 18*nwords) float bits, in the same bit order as the hash output."""
    w = S.reshape(S.shape[0], 144)[:, :nwords]
    return ((w.unsqueeze(-1) >> tSH) & 1).reshape(S.shape[0], -1).float()
def trand(n, g):
    return torch.randint(0, 1 << 18, (n, 12, 12), device=DEV, generator=g)

g0 = torch.Generator(device=DEV); g0.manual_seed(2026)
X = trand(64, g0)
same = all(np.array_equal(tpermute(X.clone(), r).cpu().numpy().astype(U), permute(X.cpu().numpy().astype(U), r)) for r in (1, 2, 3, 5, 24))
t0 = time.time(); tpermute(trand(1 << 14, g0), 24)
if DEV == "cuda": torch.cuda.synchronize()
print("GPU permutation equals reference:", same, "| 16,384 x 24 rounds in %.2f s" % (time.time() - t0))
RESULTS["part2_gpu_matches_reference"] = bool(same); save()
assert same

def diff_state(bits):
    """bits: list of (thruster, density, bit 0-17) -> (1,12,12) difference."""
    D = torch.zeros((1, 12, 12), dtype=torch.int64, device=DEV)
    for t, k, b in bits: D[0, t, k] ^= (1 << b)
    return D
DIFFS = {
    "one bit (VOID dim 1)":              [(0, 0, 0)],
    "mirror state (VOID 5 + VECTOR 5)":  [(0, 0, 4), (0, 0, 13)],
    "helix pair (VOID 1 + VECTOR 9)":    [(0, 0, 0), (0, 0, 17)],
    "rectangle (hidden from theta)":     [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0)],
}

class Net(nn.Module):
    def __init__(self, n_in, width=1024, depth=3):
        super().__init__()
        self.inp = nn.Sequential(nn.Linear(n_in, width), nn.BatchNorm1d(width), nn.ReLU())
        self.blocks = nn.ModuleList([nn.Sequential(nn.Linear(width, width), nn.BatchNorm1d(width), nn.ReLU(),
                                                   nn.Linear(width, width), nn.BatchNorm1d(width)) for _ in range(depth)])
        self.out = nn.Linear(width, 1)
    def forward(self, x):
        h = self.inp(x)
        for b in self.blocks: h = torch.relu(h + b(h))
        return self.out(h).squeeze(-1)

def make_pairs(n, rounds, D, nwords, g):
    x = trand(n, g); y = trand(n, g)
    lab = torch.randint(0, 2, (n,), device=DEV, generator=g)
    second = torch.where(lab[:, None, None] == 1, x ^ D, y)
    c0, c1 = tpermute(x, rounds), tpermute(second, rounds)
    b0, b1 = tbits(c0, nwords), tbits(c1, nwords)
    feats = torch.cat([b0, b1, (b0 != b1).float()], 1) * 2 - 1
    return feats, lab.float()

def distinguisher(rounds, D, nwords, steps, batch=2048, test_n=1 << 17, seed=1):
    torch.manual_seed(seed)
    g = torch.Generator(device=DEV); g.manual_seed(seed)
    net = Net(3 * 18 * nwords).to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-5)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=steps)
    lossf = nn.BCEWithLogitsLoss()
    net.train()
    for s in range(steps):
        f, l = make_pairs(batch, rounds, D, nwords, g)
        opt.zero_grad(); lossf(net(f), l).backward(); opt.step(); sched.step()
    net.eval(); correct = 0; total = 0
    gt = torch.Generator(device=DEV); gt.manual_seed(seed + 99991)
    with torch.no_grad():
        while total < test_n:
            f, l = make_pairs(8192, rounds, D, nwords, gt)
            correct += ((net(f) > 0).float() == l).sum().item(); total += len(l)
    acc = correct / total
    return acc, (acc - 0.5) / (0.5 / math.sqrt(total)), total

STEPS  = max(60, int(3000 * SCALE))
TEST_N = max(1 << 13, int((1 << 18) * SCALE))
VIEWS  = {"full state (2,592 bits)": 144, "digest only (first 256 bits)": 15}   # 15 words = 270 bits >= 256
ROUND_LIST = [1, 2, 3, 4, 5, 24]
RESULTS["part3"] = []
print(f"{STEPS} training steps x 2,048 pairs, tested on {TEST_N:,} fresh pairs\n")
print(f"{'view':30s} {'difference':34s} " + " ".join(f"{'r=%d' % r:>14s}" for r in ROUND_LIST))
for vname, nw in VIEWS.items():
    for dname, bits in DIFFS.items():
        D = diff_state(bits); row = []
        dead = 0
        for r in ROUND_LIST:
            if dead >= 2 and r != 24:                      # two rounds in a row at chance: skip to the control
                row.append("      -       "); continue
            t0 = time.time()
            acc, z, n = distinguisher(r, D, nw, STEPS, test_n=TEST_N)
            RESULTS["part3"].append({"view": vname, "difference": dname, "rounds": r, "accuracy": acc,
                                     "sigma": z, "test_pairs": n, "seconds": time.time() - t0}); save()
            dead = dead + 1 if abs(z) < 3 else 0
            row.append(f"{100 * acc:6.2f}% {z:+6.1f}s")
        print(f"{vname:30s} {dname:34s} " + " ".join(row))
print("\n(s = sigma above 50%; '-' = skipped after two rounds at chance)")

PAD = torch.tensor(_to_words((b"\x00" * 8 + b"\x07").ljust(RATE_BYTES, b"\x00")[:-1] + b"\x80").astype(np.int64), device=DEV)
MSH = torch.tensor([[1 << b for b in range(18)]], device=DEV)

def make_inv(n, rounds, g):
    m = torch.randint(0, 2, (n, 64), device=DEV, generator=g)
    S = PAD.repeat(n, 1, 1)
    mp = torch.cat([m, torch.zeros((n, 8), dtype=torch.int64, device=DEV)], 1).reshape(n, 4, 18)   # 64 bits -> 4 words
    S[:, 0, :4] ^= (mp * MSH).sum(-1)
    dig = tbits(tpermute(S, rounds), 15)[:, :256]
    return dig * 2 - 1, m.float()

# check the GPU hashing path against the reference on one message
gi = torch.Generator(device=DEV); gi.manual_seed(7)
d, m = make_inv(4, 24, gi)
mb = int("".join(str(int(v)) for v in m[0].tolist()[::-1]), 2).to_bytes(8, "little")
ref = np.unpackbits(np.frombuffer(kai01(mb), dtype=np.uint8), bitorder="little")
assert np.array_equal(((d[0] + 1) / 2).cpu().numpy().astype(np.uint8), ref), "inversion data path differs from the reference hash"

def inversion(rounds, steps, batch=2048, test_n=1 << 16, seed=3):
    torch.manual_seed(seed); g = torch.Generator(device=DEV); g.manual_seed(seed)
    net = Net(256, 1024, 3).to(DEV); net.out = nn.Linear(1024, 64).to(DEV)
    net.forward = lambda x: net.out(_trunk(net, x))
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=2e-3, total_steps=steps)
    lossf = nn.BCEWithLogitsLoss(); net.train()
    for s in range(steps):
        f, l = make_inv(batch, rounds, g)
        opt.zero_grad(); lossf(net.forward(f), l).backward(); opt.step(); sched.step()
    net.eval(); gt = torch.Generator(device=DEV); gt.manual_seed(seed + 5)
    correct = torch.zeros(64, device=DEV); total = 0
    with torch.no_grad():
        while total < test_n:
            f, l = make_inv(8192, rounds, gt)
            correct += ((net.forward(f) > 0).float() == l).sum(0); total += len(l)
    per_bit = (correct / total).cpu().numpy()
    z = (per_bit.mean() - 0.5) / (0.5 / math.sqrt(total * 64))
    return float(per_bit.mean()), float(per_bit.max()), float(z), total
def _trunk(net, x):
    h = net.inp(x)
    for b in net.blocks: h = torch.relu(h + b(h))
    return h

RESULTS["part4"] = []
print(f"{'rounds':>6s} {'mean bit accuracy':>18s} {'best single bit':>16s} {'sigma':>8s}")
for r in [1, 2, 3, 4, 24]:
    mean, best, z, n = inversion(r, STEPS, test_n=max(1 << 13, TEST_N // 2))
    RESULTS["part4"].append({"rounds": r, "mean_bit_accuracy": mean, "best_bit_accuracy": best, "sigma": z, "messages": n}); save()
    print(f"{r:6d} {100 * mean:17.2f}% {100 * best:15.2f}% {z:+8.1f}")

def digest_words(n, rounds, g, D=None):
    """Random one-block messages (rate words random, capacity zero). Returns first 15 output words, and for D the paired output."""
    S = torch.zeros((n, 12, 12), dtype=torch.int64, device=DEV)
    S.reshape(n, 144)[:, :113] = torch.randint(0, 1 << 18, (n, 113), device=DEV, generator=g)   # 113 words = 2,034 bits, inside the rate
    a = tpermute(S.clone(), rounds).reshape(n, 144)[:, :15]
    if D is None: return a
    return a, tpermute(S ^ D, rounds).reshape(n, 144)[:, :15]

# ---- 5a
M = int((1 << 23) * SCALE); NB = 36 if SCALE >= 1 else (30 if SCALE >= 0.1 else 22)
RESULTS["part5a"] = []
print(f"5a: {M:,} messages, first {NB} bits, expected collisions {M * (M - 1) / 2 ** (NB + 1):.1f}")
for r in [2, 3, 4, 24]:
    g = torch.Generator(device=DEV); g.manual_seed(100 + r); keys = []
    for off in range(0, M, 1 << 16):
        w = digest_words(min(1 << 16, M - off), r, g)
        keys.append(((w[:, 0] | (w[:, 1] << 18)) & ((1 << NB) - 1)).cpu())
    keys = torch.cat(keys).numpy()
    found = len(keys) - len(np.unique(keys)); exp = M * (M - 1) / 2 ** (NB + 1)
    z = (found - exp) / math.sqrt(exp)
    RESULTS["part5a"].append({"rounds": r, "messages": M, "bits": NB, "found": int(found), "expected": exp, "sigma": z}); save()
    print(f"  rounds {r:2d}: found {found:6d}  expected {exp:8.1f}  sigma {z:+.1f}")

# ---- 5b
rng = np.random.default_rng(11)
def low_weight_diffs(count):
    out = []
    for i in range(count):
        kind = i % 4; t, k, b = rng.integers(0, 12), rng.integers(0, 6), rng.integers(0, 18)   # density < 6 keeps it inside the rate (first 113 words)
        t = int(t) % 9
        if kind == 0: bits = [(t, k, b)]
        elif kind == 1: bits = [(t, k, b % 9), (t, k, 17 - (b % 9))]                              # helix pair d <-> 10-d
        elif kind == 2: bits = [(t, k, b), (t, (k + 1) % 6, b), ((t + 1) % 9, k, b), ((t + 1) % 9, (k + 1) % 6, b)]
        else: bits = [(t, k, b), (t, k, (b + 1) % 18), (t, k, (b + 2) % 18)]
        out.append(bits)
    return out
ND = max(40, int(4000 * SCALE)); NP = max(1 << 12, int((1 << 17) * SCALE))
RESULTS["part5b"] = []
print(f"\n5b: {ND:,} differences x {NP:,} pairs each")
diffs = low_weight_diffs(ND)
assert all(t * 12 + k < 113 for bits in diffs for t, k, _ in bits)
for r in [1, 2, 3]:
    g = torch.Generator(device=DEV); g.manual_seed(500 + r); hits = 0; with_hit = 0; closest = 999
    for bits in diffs:
        a, b = digest_words(NP, r, g, diff_state(bits))
        nz = (tbits_w := ((a ^ b).unsqueeze(-1) >> tSH) & 1).reshape(NP, -1)[:, :256].sum(1)
        c = int((nz == 0).sum()); hits += c; with_hit += c > 0; closest = min(closest, int(nz.min()))
    RESULTS["part5b"].append({"rounds": r, "differences": ND, "pairs_each": NP, "collisions": hits,
                              "differences_with_a_collision": int(with_hit), "closest_distance_bits": closest}); save()
    print(f"  rounds {r}: collisions {hits:,} (from {with_hit} differences); closest miss differs in {closest} of 256 bits")

print("Test vectors match:", RESULTS["part1_vectors_match"], "| GPU matches reference:", RESULTS["part2_gpu_matches_reference"])
by_r = {}
for e in RESULTS["part3"]: by_r.setdefault(e["rounds"], []).append(e)
print("\nDistinguisher: best result at each round count")
for r in sorted(by_r):
    b = max(by_r[r], key=lambda e: e["sigma"])
    print(f"  rounds {r:2d}: {100 * b['accuracy']:6.2f}%  sigma {b['sigma']:+6.1f}  ({b['view']}, {b['difference']})  -> {'DISTINGUISHED' if b['sigma'] > 5 else 'nothing found'}")
last = max([r for r in by_r if r != 24 and max(e["sigma"] for e in by_r[r]) > 5], default=0)
print(f"\nHighest round count the network could distinguish: {last} of 24")
print("Inversion: " + ", ".join(f"r{e['rounds']}={100 * e['mean_bit_accuracy']:.1f}%" for e in RESULTS["part4"]))
ctrl = [e for e in RESULTS["part3"] if e["rounds"] == 24]
print("Control (24 rounds) all within noise:", all(abs(e["sigma"]) < 4 for e in ctrl))
RESULTS["highest_round_distinguished"] = last; save()
print("\nSaved kai01_kaggle_results.json")

