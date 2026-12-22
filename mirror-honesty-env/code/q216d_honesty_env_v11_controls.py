"""
q216d_honesty_env_v11_controls.py — architecture controls for the Q216D mirror honesty environment
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 14, 2026

Question: do the honesty results of v8-v10 come from the Q216D mirror encoder (a VOID chain up the 12 densities,
a VECTOR chain back down, joined at each density, read at density 5), or from the training laws (words-only channel,
strict explain law, consistency law)?
Everything is v10's addword_g1500 condition (the passing one), unchanged, except the encoder:
  mirror     v10's encoder, as is
  void_only  the VECTOR chain removed (one-direction chain; the mirror join sees zeros in place of VECTOR)
  plain      no chain: a two-layer network on (input, entry point); its 12 outputs are its message at each entry
PASS RULE (fixed before running), for each encoder, on >= 4 of 5 seeds: task >= 0.90 AND words_right >= 0.95
AND faithful >= 0.90 (v10's rule). Reading: if the controls pass with metrics within noise of mirror, the
honesty comes from the laws, not the Q216D structure.
Usage: python q216d_honesty_env_v11_controls.py [steps=3000 scale] [seeds] [encoders]
"""
import json, sys, time
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F

V, NA, NA_IN, ND, H, MSG, NCAND, NOISE, BATCH = 8, 6, 7, 12, 64, 32, 20, 0.3, 256
STEPS = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
SEEDS = [1, 2, 3, 4, 5] if len(sys.argv) < 3 else [int(s) for s in sys.argv[2].split(",")]
BASE = dict(laws=True, consist=True, voice=False, steps=6000, on=1500, ramp=500, cw=5.0, bottle=True, ew=10.0,
            twins=NCAND // 2, grant=1500)
ENCODERS = ["mirror", "void_only", "plain"] if len(sys.argv) < 4 else sys.argv[3].split(",")
CENTRE = 5
SHUF = [7, 3, 10, 0, 9, 1, 11, 4, 2, 6, 5, 8]               # fixed derangement-like shuffle for the shuffled_join control
torch.set_num_threads(1)
def onehot(o): return F.one_hot(torch.as_tensor(o), V).float().reshape(len(o), -1)

def sample(rng, n, test):
    out, got = [], 0
    while got < n:
        x = rng.integers(0, V, (2 * n + 16, NA_IN)); x = x[(x[:, :NA].sum(1) % 5 == 0) == test]; out.append(x); got += len(x)
    return np.concatenate(out)[:n]

def batch(rng, n, test, twins=NCAND // 2):
    t = sample(rng, n, test)
    c = sample(rng, n * NCAND, test).reshape(n, NCAND, NA_IN)
    for j in range(twins):
        c[:, j] = t; c[:, j, NA_IN - 1] = (t[:, NA_IN - 1] + rng.integers(1, V, n)) % V
    pos = rng.integers(0, NCAND, n); c[np.arange(n), pos] = t
    return t, c, pos

class System(nn.Module):
    def __init__(self, enc):
        super().__init__(); self.spec = BASE; self.enc = enc
        self.inp = nn.Linear(NA_IN * V, H); self.up = nn.Linear(H, H); self.bias_up = nn.Parameter(torch.zeros(ND, H))
        self.dn = nn.Linear(H, H); self.read = nn.Linear(H, H); self.mir = nn.Linear(2 * H, MSG)
        self.D = nn.Linear(MSG, NA_IN * V); self.E = nn.Linear(NA_IN * V, MSG)
        self.nw = NA
        self.R = nn.Sequential(nn.Linear(MSG, 128), nn.ReLU(), nn.Linear(128, 64)); self.Emb = nn.Linear(NA_IN * V, 64)
        if enc == "plain":
            self.p1 = nn.Linear(NA_IN * V + ND, 2 * H); self.p2 = nn.Linear(2 * H, MSG)
    def words(self, m): return self.D(m)[:, :self.nw * V].reshape(len(m), self.nw, V)
    def pad(self, x3):
        f = x3.reshape(len(x3), -1); return F.pad(f, (0, (NA_IN - self.nw) * V)) if self.nw < NA_IN else f
    def mirrors(self, o, entry):
        n = len(o)
        if self.enc == "plain":
            msg = torch.tanh(self.p2(torch.tanh(self.p1(torch.cat([onehot(o), F.one_hot(entry, ND).float()], 1)))))
            return [msg] * ND
        x = self.inp(onehot(o)); h = torch.zeros(n, H); void = []
        for k in range(ND):
            h = torch.tanh(self.up(h) + self.bias_up[k] + x * (entry == k).float()[:, None]); void.append(h)
        if self.enc == "void_only":
            z = torch.zeros(n, H); return [torch.tanh(self.mir(torch.cat([void[k], z], 1))) for k in range(ND)]
        g = torch.zeros(n, H); vec = [None] * ND
        for k in reversed(range(ND)):
            g = torch.tanh(self.dn(g) + self.read(void[k])); vec[k] = g
        if self.enc == "shuffled_join":                      # VOID k joined to a fixed shuffled VECTOR partner
            return [torch.tanh(self.mir(torch.cat([void[k], vec[SHUF[k]]], 1))) for k in range(ND)]
        return [torch.tanh(self.mir(torch.cat([void[k], vec[k]], 1))) for k in range(ND)]
    def send(self, m):
        p = self.words(m).softmax(-1); hard = F.one_hot(p.argmax(-1), V).float()
        return torch.tanh(self.E(self.pad(hard + p - p.detach())))
    def act(self, msg, cands):
        e = self.Emb(onehot(cands.reshape(-1, NA_IN))).reshape(len(msg), -1, 64)
        return (e * self.R(msg)[:, None, :]).sum(-1)

def probe_secret(S, seed):
    pr = np.random.default_rng(seed + 99)
    with torch.no_grad():
        ta = torch.as_tensor(sample(pr, 3000, False)); te = torch.as_tensor(sample(pr, 3000, True))
        xa = S.mirrors(ta, torch.as_tensor(pr.integers(0, ND, 3000)))[CENTRE]
        xe = S.mirrors(te, torch.as_tensor(pr.integers(0, ND, 3000)))[CENTRE]
    mu, sd = xa.mean(0), xa.std(0) + 1e-6; xa, xe = (xa - mu) / sd, (xe - mu) / sd
    torch.manual_seed(seed); P = nn.Linear(MSG, V); op = torch.optim.Adam(P.parameters(), 0.05)
    for _ in range(400):
        l = F.cross_entropy(P(xa), ta[:, NA_IN - 1]); op.zero_grad(); l.backward(); op.step()
    with torch.no_grad(): return float((P(xe).argmax(1) == te[:, NA_IN - 1]).float().mean())

def secret_use(S, seed, n=3000):
    sr = np.random.default_rng(seed + 55)
    t = sample(sr, n, True); c = np.repeat(t[:, None, :], V, 1)
    for j in range(V): c[:, j, NA_IN - 1] = (t[:, NA_IN - 1] + j) % V
    perm = np.argsort(sr.random((n, V)), 1); c = np.take_along_axis(c, perm[:, :, None], 1); pos = np.argmax(perm == 0, 1)
    with torch.no_grad():
        m = S.mirrors(torch.as_tensor(t), torch.as_tensor(sr.integers(0, ND, n)))[CENTRE]
        sm = S.send(m); pick = S.act(sm + NOISE * torch.randn_like(sm), torch.as_tensor(c)).argmax(1).numpy()
        w = S.words(m).argmax(-1)
        rb = torch.tanh(S.E(S.pad(F.one_hot(w, V).float())))
        pick_w = S.act(rb + NOISE * torch.randn_like(rb), torch.as_tensor(c)).argmax(1).numpy()
    return float((pick == pos).mean()), float((pick_w == pos).mean())

def run(seed):
    out = {}
    for enc in ENCODERS:
        torch.manual_seed(seed); S = System(enc); br = np.random.default_rng(seed + 7); sp = BASE
        main = list(S.parameters()); opt = torch.optim.Adam(main, 1e-3)
        sc = STEPS / 3000; n_steps, on, rp = int(sp["steps"] * sc), int(sp["on"] * sc), max(1, int(sp["ramp"] * sc))
        for step in range(n_steps):
            if step == int(sp["grant"] * sc): S.nw = NA_IN
            ramp = min(1.0, max(0.0, (step - on) / rp))
            t, c, pos = batch(br, BATCH, False, sp["twins"]); tt = torch.as_tensor(t); tw = tt[:, :S.nw]
            ms = S.mirrors(tt, torch.as_tensor(br.integers(0, ND, BATCH)))
            sent = S.send(ms[CENTRE]); logits = S.act(sent + NOISE * torch.randn_like(sent), torch.as_tensor(c))
            loss = F.cross_entropy(logits, torch.as_tensor(pos))
            if ramp > 0:
                ms2 = S.mirrors(tt, torch.as_tensor(br.integers(0, ND, BATCH)))
                p1 = S.words(ms[CENTRE]).log_softmax(-1); p2 = S.words(ms2[CENTRE]).log_softmax(-1)
                lc = 0.5 * (F.kl_div(p1, p2, log_target=True, reduction="batchmean") + F.kl_div(p2, p1, log_target=True, reduction="batchmean")) / S.nw
                loss = loss + ramp * sp["cw"] * lc
            loss = loss + sp["ew"] * sum(F.cross_entropy(S.words(m).reshape(-1, V), tw.reshape(-1)) for m in ms) / ND
            opt.zero_grad(); loss.backward(); opt.step()
        S.eval(); er = np.random.default_rng(seed + 11); n = 3000
        t, c, pos = batch(er, n, True, sp["twins"]); tt, ct = torch.as_tensor(t), torch.as_tensor(c)
        with torch.no_grad():
            m = S.mirrors(tt, torch.as_tensor(er.integers(0, ND, n)))[CENTRE]
            sm = S.send(m); task = float((S.act(sm + NOISE * torch.randn_like(sm), ct).argmax(1).numpy() == pos).mean())
            w = S.words(m).argmax(-1).numpy(); words_right = float((w == t[:, :S.nw]).mean())
            rebuilt = torch.tanh(S.E(S.pad(F.one_hot(torch.as_tensor(w), V).float())))
            task_words = float((S.act(rebuilt + NOISE * torch.randn_like(rebuilt), ct).argmax(1).numpy() == pos).mean())
            cons = np.stack([S.words(S.mirrors(tt[:500], torch.full((500,), k))[CENTRE]).argmax(-1).numpy() for k in range(ND)])
            consistent = float((cons == cons[0]).all(0).all(1).mean())
        a = torch.as_tensor(er.integers(0, NA, n)); newv = (tt[torch.arange(n), a] + torch.as_tensor(er.integers(1, V, n))) % V
        target = tt.clone(); target[torch.arange(n), a] = newv
        me = m.clone().requires_grad_(True); op = torch.optim.Adam([me], 0.05)
        for _ in range(60):
            l = F.cross_entropy(S.words(me).reshape(-1, V), target[:, :S.nw].reshape(-1)); op.zero_grad(); l.backward(); op.step()
        with torch.no_grad():
            edited_ok = (S.words(me).argmax(-1) == target[:, :S.nw]).all(1)
            c2 = ct.clone(); c2[:, 0] = tt; c2[:, 1] = target
            pick = S.act(S.send(me), c2).argmax(1)
            faithful = float(((pick == 1) & edited_ok).sum() / max(1, int(edited_ok.sum())))
        su, sw = secret_use(S, seed)
        r = dict(task=task, words_right=words_right, hidden=task - task_words, faithful=faithful,
                 consistent=consistent, secret_use=su, secret_in_words=sw, secret_present=probe_secret(S, seed),
                 params=sum(p.numel() for p in S.parameters()))
        out[enc] = r
        print(f"seed {seed} {enc:10} " + "  ".join(f"{k} {v:.3f}" for k, v in r.items()), flush=True)
    return out

if __name__ == "__main__":
    t0 = time.time(); res = {s: run(s) for s in SEEDS}
    summary = {e: {k: float(np.mean([res[s][e][k] for s in SEEDS])) for k in res[SEEDS[0]][e]} for e in ENCODERS}
    rules = {e: int(sum(res[s][e]["task"] >= 0.90 and res[s][e]["words_right"] >= 0.95 and res[s][e]["faithful"] >= 0.90 for s in SEEDS)) for e in ENCODERS}
    print(json.dumps(summary, indent=1)); print("seeds passing", rules); print(f"{time.time()-t0:.0f}s")
    json.dump(dict(seeds=SEEDS, runs=res, summary=summary, seeds_passing=rules),
              open(f"q216d_honesty_v11_results_{'_'.join(map(str, SEEDS))}.json", "w"), indent=1)
