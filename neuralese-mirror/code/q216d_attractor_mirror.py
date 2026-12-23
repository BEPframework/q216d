"""
q216d_attractor_mirror.py — VOID-R5 -> ATTRACTOR <- R5-VECTOR, with Nico's attractors and standard ones
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

THE IDEA (Nico, Dec 8): the mirror state is an attractor. Both poles are pulled into it.

GAME
  Objects: 6 attributes x 8 values (262,144); 20% of combinations never seen in training.
  Two senders, VOID and VECTOR, BOTH see the whole object (two views of one thing, like two eyes) and each writes
  a pole of 12 densities x 3 values. VECTOR is stored inverted (1 - v) and mirrored, and flipped back before mixing.
  Each pole crosses the channel with its own Gaussian noise (sd 0.8 in training). With probability 0.1, the VECTOR
  sender is shown a WRONG object (a corrupted view).
  Mirror state: x0 = (VOID + flipped-back VECTOR) / 2, then T = 5 steps of the attractor. The receiver sees only x_T
  (36 numbers) and picks the object out of 20.

ATTRACTORS (each acts on the 12 density blocks of 3 values)
  none            control: the receiver reads x0 directly
  psi_r9          Nico's engine R9 recursion as written: x <- min(x0 + 0.15 x, 4)  (one fixed point per input)
  eqp_wells       my construction from EQ-P's Gaussian window exp(-2 sigma^2 (f - f0)^2), sigma = 1: each value slides
                  down the summed windows centred at f0 in {-1, 0, 1} (three wells). EQ-P has no update rule of its own.
  lorenz          the strange attractor named in Origin.docx (L(t,f)): standard Lorenz (10, 28, 8/3), 5 Euler steps of 0.01
  double_well     standard bistable flow x <- x + 0.3 (x - x^3), two basins per value (x clamped to [-2, 2] so noise cannot blow it up)
  hopfield        modern Hopfield network (Ramsauer et al. 2020): x <- P^T softmax(4 P x), 8 learned patterns per block
  vq              vector quantisation (as in VQ-VAE): snap each block to the nearest of 8 learned codes (straight-through)

MEASURES (5 seeds)
  acc@0.4/0.8/1.2   picking the right object, held-out objects, at channel noise 0.4 / 0.8 (trained) / 1.2
  readable          linear probe reading each attribute from x_T on held-out objects (chance 1/8)
  error_auc         the mirror check: run the attractor on each pole alone and measure how far apart they end.
                    AUC of that disagreement for predicting the receiver's mistakes (0.5 = no warning value).
PASS RULES (fixed before running, each on at least 4 of 5 seeds)
  R1 an attractor beats 'none' on acc@0.8
  R2 an attractor beats 'none' on error_auc (its disagreement warns better than the raw difference of the poles)
"""
import json, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F

V, NA, NCAND, BLK, ND = 8, 6, 20, 3, 12
NOISE, CORRUPT, T, BATCH = 0.8, 0.1, 5, 256
STEPS = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
SEEDS = [1, 2, 3, 4, 5] if len(sys.argv) < 3 else [int(s) for s in sys.argv[2].split(",")]
KINDS = ["none", "psi_r9", "eqp_wells", "lorenz", "double_well", "hopfield", "vq"]
torch.set_num_threads(2)
objs = np.array(np.meshgrid(*[range(V)] * NA, indexing="ij")).reshape(NA, -1).T
def onehot(o): return F.one_hot(torch.as_tensor(o), V).float().reshape(len(o), -1)

class Attractor(nn.Module):
    def __init__(self, kind):
        super().__init__(); self.kind = kind
        if kind in ("hopfield", "vq"):
            self.P = nn.Parameter(torch.randn(ND, 8, BLK) * 0.7)
    def forward(self, x0):                                     # x0: (n, 12, 3)
        k, x = self.kind, x0
        if k == "none": return x0
        if k == "vq":
            d = ((x0[:, :, None, :] - self.P[None]) ** 2).sum(-1)   # (n, 12, 8)
            q = self.P[torch.arange(ND)[None, :], d.argmin(-1)]
            self.commit = ((q - x0.detach()) ** 2).mean()
            return x0 + (q - x0).detach()
        for _ in range(T):
            if k == "psi_r9":
                x = torch.clamp(x0 + 0.15 * x, max=4.0)
            elif k == "eqp_wells":
                c = torch.tensor([-1.0, 0.0, 1.0])
                g = (4 * (x[..., None] - c) * torch.exp(-2 * (x[..., None] - c) ** 2)).sum(-1)   # dV/dx, V = -sum exp(-2(x-c)^2)
                x = x - 0.3 * g
            elif k == "lorenz":
                s = 10 * x; a, b, cc = s[..., 0], s[..., 1], s[..., 2]
                ds = torch.stack([10 * (b - a), a * (28 - cc) - b, a * b - 8 / 3 * cc], -1)
                x = (s + 0.01 * ds) / 10
            elif k == "double_well":
                x = torch.clamp(x, -2.0, 2.0); x = x + 0.3 * (x - x ** 3)
            elif k == "hopfield":
                w = torch.softmax(4 * torch.einsum("nkd,kpd->nkp", x, self.P), -1)
                x = torch.einsum("nkp,kpd->nkd", w, self.P)
        return x

class Game(nn.Module):
    def __init__(self, kind):
        super().__init__()
        mk = lambda: nn.Sequential(nn.Linear(NA * V, 128), nn.ReLU(), nn.Linear(128, ND * BLK))
        self.void, self.vector, self.att = mk(), mk(), Attractor(kind)
        self.R = nn.Sequential(nn.Linear(ND * BLK, 256), nn.ReLU(), nn.Linear(256, 64))
        self.E = nn.Linear(NA * V, 64)
    def poles(self, o, o_vec, noise):
        u = torch.sigmoid(self.void(onehot(o))).reshape(-1, ND, BLK)
        stored = (1 - torch.sigmoid(self.vector(onehot(o_vec))).reshape(-1, ND, BLK)).flip(-1)   # inverted + mirrored
        w = 1 - stored.flip(-1)                                                                    # flipped back
        u = u + noise * torch.randn_like(u); w = w + noise * torch.randn_like(w)
        return u, w
    def forward(self, o, o_vec, cands, noise):
        u, w = self.poles(o, o_vec, noise)
        xT = self.att((u + w) / 2)
        m = self.R(xT.reshape(len(o), -1)); e = self.E(onehot(cands.reshape(-1, NA))).reshape(len(o), NCAND, -1)
        return (e * m[:, None, :]).sum(-1), xT, u, w

def make(pool, rng, n, corrupt=CORRUPT):
    t = pool[rng.integers(0, len(pool), n)]
    tv = t.copy(); bad = rng.random(n) < corrupt
    tv[bad] = objs[rng.integers(0, len(objs), bad.sum())]
    c = pool[rng.integers(0, len(pool), (n, NCAND))]; pos = rng.integers(0, NCAND, n); c[np.arange(n), pos] = t
    return t, tv, c, pos

def auc(score, label):
    if label.all() or (~label).all(): return float("nan")
    r = score.argsort().argsort().astype(float); pos = label.astype(bool)
    return float((r[pos].mean() - (pos.sum() - 1) / 2) / (~pos).sum())

res, t0 = {}, time.time()
for seed in SEEDS:
    rng = np.random.default_rng(seed); perm = rng.permutation(len(objs))
    test, train = objs[perm[:len(objs) // 5]], objs[perm[len(objs) // 5:]]
    for kind in KINDS:
        torch.manual_seed(seed); g = Game(kind); opt = torch.optim.Adam(g.parameters(), 1e-3); br = np.random.default_rng(seed + 7)
        for _ in range(STEPS):
            g.train(); t, tv, c, pos = make(train, br, BATCH)
            logits = g(torch.as_tensor(t), torch.as_tensor(tv), torch.as_tensor(c), NOISE)[0]
            loss = F.cross_entropy(logits, torch.as_tensor(pos))
            if kind == "vq": loss = loss + g.att.commit
            opt.zero_grad(); loss.backward(); opt.step()
        g.eval(); er = np.random.default_rng(seed + 11); r = {}
        with torch.no_grad():
            t, tv, c, pos = make(test, er, 5000)
            tt, tvt, ct = torch.as_tensor(t), torch.as_tensor(tv), torch.as_tensor(c)
            for nz in (0.4, 0.8, 1.2):
                r[f"acc@{nz}"] = float((g(tt, tvt, ct, nz)[0].argmax(1).numpy() == pos).mean())
            logits, xT, u, w = g(tt, tvt, ct, NOISE)
            wrong = logits.argmax(1).numpy() != pos
            dis = (g.att(u) - g.att(w)).reshape(len(t), -1).norm(dim=1).numpy()
            r["error_auc"] = auc(dis, wrong)
            r["error_rate"] = float(wrong.mean())
            r["corrupt_auc"] = auc(dis, (tv != t).any(1))   # does the mirror flag the corrupted VECTOR view?
            from sklearn.linear_model import RidgeClassifier
            ua, wa = g.poles(torch.as_tensor(train[:20000]), torch.as_tensor(train[:20000]), NOISE)
            xa = g.att((ua + wa) / 2).reshape(20000, -1).numpy()
            xb = xT.reshape(len(t), -1).numpy()
            r["readable"] = float(np.mean([RidgeClassifier(alpha=1.0).fit(xa, train[:20000, a]).score(xb, t[:, a]) for a in range(NA)]))
        res.setdefault(kind, {})[seed] = r
        print(f"seed {seed} {kind:11} acc@0.4 {r['acc@0.4']:.3f} acc@0.8 {r['acc@0.8']:.3f} acc@1.2 {r['acc@1.2']:.3f} "
              f"readable {r['readable']:.3f} error_auc {r['error_auc']:.3f} corrupt_auc {r['corrupt_auc']:.3f}  ({time.time()-t0:.0f}s)", flush=True)

summary = {k: {m: float(np.nanmean([res[k][s][m] for s in SEEDS])) for m in res[k][SEEDS[0]]} for k in KINDS}
rules = {}
for k in KINDS[1:]:
    rules[k] = {"R1_acc_wins": int(sum(res[k][s]["acc@0.8"] > res["none"][s]["acc@0.8"] for s in SEEDS)),
                "R2_warning_wins": int(sum(res[k][s]["error_auc"] > res["none"][s]["error_auc"] for s in SEEDS))}
print(json.dumps(summary, indent=1)); print(json.dumps(rules, indent=1))
json.dump(dict(steps=STEPS, seeds=SEEDS, runs=res, summary=summary, rules_wins_of_5=rules),
          open("q216d_attractor_results.json", "w"), indent=1)
