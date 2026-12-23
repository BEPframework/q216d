"""
q216d_neuralese_comm.py — three AIs talk only in neuralese, through a Q216D channel or a plain one
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

GAME (a referential game, the standard setting of the neuralese literature)
  Objects have 6 attributes x 8 values (262,144 objects); 20% of combinations are held out and never seen in training.
  Sender A sees attributes 1-3, sender B sees attributes 4-6. Neither sees the whole object.
  They write vectors (no words). The receiver sees only the channel, plus 20 candidate objects, and must pick the right one.
  Gaussian noise (sd 0.5) is added to what crosses a continuous channel, so 24 numbers are a tight squeeze.

CHANNELS (what the receiver is allowed to see)
  q216d_dim5    A writes the VOID pole and B the VECTOR pole (stored inverted and mirrored, d -> 10 - d) of one thruster,
                12 densities x 8 dims. The receiver sees ONLY dim 5: per density the pressure sums
                APP = sum (VOID - 0.22)/8 and VEP = sum (VECTOR - 0.22)/8. 24 numbers.
  q216d_trit    Same thruster; the receiver sees ONLY the observer trit of each density (void-obs / vec-obs /
                mirror / hold, thresholds 0.20 and 0.07), 12 four-state symbols (straight-through gradient).
  plain_24      control for dim5: A and B each write 12 numbers directly. 24 numbers.
  grouped_24    control for dim5: the same sums, but over random groups of 8 of the 192 thruster values
                (A's and B's values mixed), not over densities and poles. 24 numbers.
  plain_trit    control for trit: 12 four-state symbols, each chosen from A's and B's summed logits (Gumbel straight-through).
  full_rocket   reference: the receiver sees all 192 thruster values.

MEASURES (5 seeds each)
  test_acc      picking the right object among 20, on held-out combinations (generalisation)
  train_acc     the same on training objects
  readable      a linear probe trained on training messages reads each attribute from held-out messages
                (mean accuracy over the 6 attributes; chance 1/8): can an outsider translate the neuralese?
PASS RULE (fixed before running): a Q216D channel passes if it beats its control(s) on test_acc on at least 4 of 5 seeds.
"""
import json, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F

V, NA, NCAND, NOISE, STEPS, BATCH = 8, 6, 20, 0.5, int(sys.argv[1]) if len(sys.argv) > 1 else 4000, 256
THETA, THETA5, LOW = 0.22, 0.20, 0.07
SEEDS = [1, 2, 3, 4, 5] if len(sys.argv) < 3 else [int(s) for s in sys.argv[2].split(",")]
CHANNELS = ["q216d_dim5", "plain_24", "grouped_24", "q216d_trit", "plain_trit", "full_rocket"]
torch.set_num_threads(2)

objs = np.array(np.meshgrid(*[range(V)] * NA, indexing="ij")).reshape(NA, -1).T      # (262144, 6)
def onehot(o): return F.one_hot(torch.as_tensor(o), V).float().reshape(len(o), -1)

class Sender(nn.Module):
    def __init__(self, out):
        super().__init__(); self.f = nn.Sequential(nn.Linear(NA // 2 * V, 128), nn.ReLU(), nn.Linear(128, out))
    def forward(self, x): return self.f(x)

class Game(nn.Module):
    def __init__(self, ch, seed):
        super().__init__(); self.ch = ch
        out = {"plain_24": 12, "plain_trit": 48}.get(ch, 96)                           # 96 = 12 densities x 8 dims
        self.A, self.B = Sender(out), Sender(out)
        msg = {"q216d_dim5": 24, "plain_24": 24, "grouped_24": 24, "q216d_trit": 48, "plain_trit": 48, "full_rocket": 192}[ch]
        self.R = nn.Sequential(nn.Linear(msg, 256), nn.ReLU(), nn.Linear(256, 64))
        self.E = nn.Sequential(nn.Linear(NA * V, 64))
        self.register_buffer("groups", torch.as_tensor(np.random.default_rng(seed + 99).permutation(192)))

    def message(self, o, noise=True):
        x = onehot(o); a, b = self.A(x[:, :NA // 2 * V]), self.B(x[:, NA // 2 * V:])
        nz = (lambda m: m + NOISE * torch.randn_like(m)) if noise else (lambda m: m)
        if self.ch == "plain_24": return nz(torch.sigmoid(torch.cat([a, b], 1)))
        if self.ch == "plain_trit":
            lg = (a + b).reshape(-1, 12, 4)
            y = F.gumbel_softmax(lg, tau=1.0, hard=True) if self.training else F.one_hot(lg.argmax(-1), 4).float()
            return y.reshape(-1, 48)
        void = torch.sigmoid(a).reshape(-1, 12, 8)
        vector = (1 - torch.sigmoid(b).reshape(-1, 12, 8)).flip(-1)                    # inverted and mirrored
        if self.ch == "full_rocket": return nz(torch.cat([void, vector], 1).reshape(-1, 192))
        if self.ch == "grouped_24":
            allv = torch.cat([void.reshape(-1, 96), vector.reshape(-1, 96)], 1)[:, self.groups]
            return nz(((allv.reshape(-1, 24, 8) - THETA) / 8).sum(-1))
        app, vep = ((void - THETA) / 8).sum(-1), ((vector - THETA) / 8).sum(-1)          # (n, 12) each
        if self.ch == "q216d_dim5": return nz(torch.cat([app, vep], 1))
        # q216d_trit: hard rule forward, soft scores backward
        k = 30.0
        soft = torch.stack([k * ((app - THETA5) - (vep - THETA5)) * 0.5 + k * torch.minimum(app - THETA5, THETA5 - vep),
                            k * ((vep - THETA5) - (app - THETA5)) * 0.5 + k * torch.minimum(vep - THETA5, THETA5 - app),
                            k * torch.minimum(LOW - app, LOW - vep), torch.zeros_like(app)], -1).softmax(-1)
        hard = torch.where((app > THETA5) & (vep < THETA5), 0, torch.where((vep > THETA5) & (app < THETA5), 1,
                           torch.where((app < LOW) & (vep < LOW), 2, 3)))
        hard = F.one_hot(hard, 4).float()
        return (hard + soft - soft.detach()).reshape(-1, 48)

    def forward(self, o, cands, noise=True):
        m = self.R(self.message(o, noise)); e = self.E(onehot(cands.reshape(-1, NA))).reshape(len(o), NCAND, -1)
        return (e * m[:, None, :]).sum(-1)

def batch(pool, rng, n):
    t = pool[rng.integers(0, len(pool), n)]
    c = pool[rng.integers(0, len(pool), (n, NCAND))]; pos = rng.integers(0, NCAND, n)
    c[np.arange(n), pos] = t
    return t, c, pos

def evaluate(g, targets, pool, rng, reps=5):
    g.eval(); acc = []
    with torch.no_grad():
        for _ in range(reps):
            c = pool[rng.integers(0, len(pool), (len(targets), NCAND))]; pos = rng.integers(0, NCAND, len(targets))
            c[np.arange(len(targets)), pos] = targets
            acc.append((g(targets, torch.as_tensor(c)).argmax(1).numpy() == pos).mean())
    return float(np.mean(acc))

def readable(g, train, test):
    from sklearn.linear_model import RidgeClassifier
    g.eval()
    with torch.no_grad():
        mtr, mte = g.message(train, noise=False).numpy(), g.message(test, noise=False).numpy()
    return float(np.mean([RidgeClassifier(alpha=1.0).fit(mtr, train[:, a]).score(mte, test[:, a]) for a in range(NA)]))

res, t0 = {}, time.time()
for seed in SEEDS:
    rng = np.random.default_rng(seed); perm = rng.permutation(len(objs))
    test, train = objs[perm[:len(objs) // 5]], objs[perm[len(objs) // 5:]]
    test_e, train_e = test[:5000], train[:5000]          # evaluation subsets
    for ch in CHANNELS:
        torch.manual_seed(seed); g = Game(ch, seed); opt = torch.optim.Adam(g.parameters(), 1e-3); br = np.random.default_rng(seed + 7)
        for step in range(STEPS):
            g.train(); t, c, pos = batch(train, br, BATCH)
            loss = F.cross_entropy(g(torch.as_tensor(t), torch.as_tensor(c)), torch.as_tensor(pos))
            opt.zero_grad(); loss.backward(); opt.step()
        er = np.random.default_rng(seed + 11)
        r = dict(test_acc=evaluate(g, test_e, objs, er), train_acc=evaluate(g, train_e, objs, er), readable=readable(g, train[:20000], test_e))
        res.setdefault(ch, {})[seed] = r
        print(f"seed {seed} {ch:12} test {r['test_acc']:.3f}  train {r['train_acc']:.3f}  readable {r['readable']:.3f}  ({time.time()-t0:.0f}s)", flush=True)

summary = {}
for ch in CHANNELS:
    summary[ch] = {k: float(np.mean([res[ch][s][k] for s in SEEDS])) for k in ("test_acc", "train_acc", "readable")}
def wins(a, b): return int(sum(res[a][s]["test_acc"] > res[b][s]["test_acc"] for s in SEEDS))
verdict = {"q216d_dim5 vs plain_24": wins("q216d_dim5", "plain_24"), "q216d_dim5 vs grouped_24": wins("q216d_dim5", "grouped_24"),
           "q216d_trit vs plain_trit": wins("q216d_trit", "plain_trit")}
print(json.dumps(summary, indent=1)); print(verdict)
json.dump(dict(steps=STEPS, seeds=SEEDS, runs=res, summary=summary, wins_of_5=verdict),
          open("q216d_comm_results.json", "w"), indent=1)
