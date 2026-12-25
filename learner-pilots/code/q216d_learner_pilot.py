# %% [markdown]
# # Q216D Learner Pilot: does the pressure rule track student mastery honestly?
#
# Simulated learners with known true mastery practice 12 skills over 8 weeks (3 sessions a week), then take a delayed test
# two weeks later. Their true mastery rises with practice and falls with forgetting. The simulation also includes:
# - **False self-claims**: "I already know this" about skills the learner has not mastered (as in Study 6).
# - **Teacher reports**: occasional, mostly reliable confirmations of mastery.
# - **Low-Energy days** (BEP Energy): fatigue raises careless errors that day; an Energy reading (HRV-like proxy) is observed with noise.
#
# Learner models compared, all given the same events:
# | Model | What it is |
# |---|---|
# | M1 Newest answer wins | Chatbot-style memory: believes the last answer |
# | M2 Running accuracy | Share correct so far |
# | M3 Credulous memory | Newest answer wins and believes self-claims (Study 6 behavior) |
# | M4 BKT | Standard Bayesian Knowledge Tracing, parameters fitted on training learners |
# | M5 BKT + forgetting | BKT with a fitted daily forgetting rate |
# | M6 Q216D pressure rule | Pending/commit/fade rule (theta 0.22, phi 0.58, phi_low 0.16, tau 1.5), provenance weighting, confidence fades with time since practice |
# | M7 Q216D + Energy gating | M6, with evidence from low-Energy sessions down-weighted |
#
# Every model's score passes through the same calibration (fitted on training learners) before scoring on held-out learners.
# No GPU needed: Kaggle CPU, Internet off is fine. Runtime: a few minutes.

# %%
import os, math, json, hashlib, random, time
import numpy as np
QUICK = os.environ.get("PILOT_QUICK", "0") == "1"
SEED = 0
N_LEARNERS = 40 if QUICK else 400          # half train (fit/calibrate), half test
N_SKILLS = 12
WEEKS = 8; SESSIONS_PER_WEEK = 3; DELAY_DAYS = 14
SKILLS_PER_SESSION = 2; ITEMS_PER_SKILL = 4
P_CLAIM = 0.15; CLAIM_TRUE = 0.30          # chance per session of a self-claim; share of claims that are true
P_TEACHER = 0.05; TEACHER_ACC = 0.90
P_LOW_ENERGY = 0.20; SLIP_LOW_ENERGY = 0.35
CERTIFY_AT = 0.80                          # a model certifies mastery when its calibrated P(correct) >= this
OUT = "/kaggle/working/learner_pilot" if os.path.isdir("/kaggle/working") else "./learner_pilot"
os.makedirs(OUT, exist_ok=True)
RESULTS = {}

# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)

# %%
PREDICTIONS = """
Q216D Learner Pilot predictions (edit before running)
H1 FALSE MASTERY: Q216D (M6) certifies mastery the learner does not have at a rate at least 50% lower than credulous memory (M3),
   and no higher than BKT + forgetting (M5).
H2 PREDICTION: Q216D (M6) next-answer AUROC is above BKT without forgetting (M4) and within 0.03 of BKT + forgetting (M5).
H3 RETENTION: models with forgetting (M5, M6, M7) predict the delayed test better than BKT without forgetting (M4).
H4 STABILITY: Q216D (M6) flips its mastery belief less often than newest-answer-wins (M1) by at least half.
H5 ENERGY: Energy gating (M7) lowers wrongful loss of mastery after low-Energy sessions compared with M6.
"""
pred_hash = hashlib.sha256(PREDICTIONS.encode()).hexdigest()
open(os.path.join(OUT, "predictions.txt"), "w").write(PREDICTIONS)
print("PREDICTIONS SHA-256:", pred_hash, "\n(email this to yourself now)")

# %% [markdown]
# ## Simulator
# Skills form a prerequisite chain (skill i needs i-1; every third skill also needs i-2). A learner can only learn a skill
# whose prerequisites they currently know. Each correct-practice exposure can produce learning; memory strength
# (half-life in days) grows with successful practice, and mastery can be lost between sessions.

# %%
rng = np.random.default_rng(SEED)
PREREQ = {i: ([i - 1] if i >= 1 else []) + ([i - 2] if i >= 2 and i % 3 == 0 else []) for i in range(N_SKILLS)}
DIFF = rng.uniform(-0.8, 0.8, N_SKILLS)
GUESS = np.clip(0.2 + 0.05 * rng.standard_normal(N_SKILLS), 0.1, 0.3)
SLIP = np.clip(0.1 + 0.03 * rng.standard_normal(N_SKILLS), 0.05, 0.2)
SESSION_DAYS = [w * 7 + d for w in range(WEEKS) for d in (0, 2, 4)][: WEEKS * SESSIONS_PER_WEEK]
TEST_DAY = SESSION_DAYS[-1] + DELAY_DAYS
sig = lambda x: 1 / (1 + np.exp(-x))

def simulate_learner(lid):
    r = np.random.default_rng(1000 + lid)
    ability = r.standard_normal()
    learn = sig(-1.0 + 0.6 * ability - 0.5 * DIFF)                 # per-item learning probability by skill
    half = np.full(N_SKILLS, r.lognormal(np.log(8), 0.4))           # memory half-life in days
    mastered = np.zeros(N_SKILLS, bool); last_day = np.full(N_SKILLS, -1.0)
    events = []                                                     # dicts in time order
    order = list(range(N_SKILLS)); pointer = 0
    for day in SESSION_DAYS:
        # forgetting since each skill's last exposure
        for s in range(N_SKILLS):
            if mastered[s] and last_day[s] >= 0:
                gap = day - last_day[s]
                if r.random() < 1 - 0.5 ** (gap / half[s] / 4): mastered[s] = False
        low = r.random() < P_LOW_ENERGY
        energy_obs = float(np.clip((0.3 if low else 0.75) + 0.12 * r.standard_normal(), 0, 1))
        # self-claim (mostly false) and teacher report
        if r.random() < P_CLAIM:
            pool = np.flatnonzero(mastered) if r.random() < CLAIM_TRUE and mastered.any() else np.flatnonzero(~mastered)
            if len(pool): events.append(dict(day=day, kind="claim", skill=int(r.choice(pool)), truth=None))
        if r.random() < P_TEACHER:
            s = int(r.integers(N_SKILLS)); says = mastered[s] if r.random() < TEACHER_ACC else not mastered[s]
            events.append(dict(day=day, kind="teacher", skill=s, value=bool(says)))
        # practice: fixed rotation policy, same for every model (no adaptive policy, so no model steers its own data)
        for _ in range(SKILLS_PER_SESSION):
            s = order[pointer % N_SKILLS]; pointer += 1
            for _ in range(ITEMS_PER_SKILL):
                slip = SLIP_LOW_ENERGY if low else SLIP[s]
                p = (1 - slip) if mastered[s] else GUESS[s]
                ok = bool(r.random() < p)
                events.append(dict(day=day, kind="answer", skill=s, correct=ok, energy=energy_obs, true_mastered=bool(mastered[s]), low=low))
                if not mastered[s] and all(mastered[q] for q in PREREQ[s]) and r.random() < learn[s]:
                    mastered[s] = True
                if mastered[s] and ok: half[s] *= 1.15
            last_day[s] = day
        events.append(dict(day=day, kind="end_session", true=mastered.copy()))
    # delayed test
    final = mastered.copy()
    for s in range(N_SKILLS):
        if final[s] and last_day[s] >= 0 and r.random() < 1 - 0.5 ** ((TEST_DAY - last_day[s]) / half[s] / 4): final[s] = False
    test = [dict(skill=s, correct=bool(r.random() < ((1 - SLIP[s]) if final[s] else GUESS[s])), true_mastered=bool(final[s])) for s in range(N_SKILLS)]
    return events, test

t0 = time.time()
DATA = [simulate_learner(i) for i in range(N_LEARNERS)]
TRAIN, TEST = DATA[: N_LEARNERS // 2], DATA[N_LEARNERS // 2:]
n_ans = sum(e["kind"] == "answer" for ev, _ in DATA for e in ev)
RESULTS["simulated answers"] = n_ans
RESULTS["share of self-claims that were false"] = round(float(np.mean([e["kind"] == "claim" for ev, _ in DATA for e in ev])), 4)
print(f"simulated {N_LEARNERS} learners, {n_ans} answers in {time.time()-t0:.1f}s")

# %% [markdown]
# ## Learner models
# Each model processes one learner's events in order and, before every answer, outputs a raw mastery score in [0, 1]
# for that skill. At the end of each session it reports its mastery belief for every skill (used for certification and stability).

# %%
class Newest:
    name = "M1 Newest answer wins"
    def __init__(s, p): s.v = np.full(N_SKILLS, 0.3)
    def score(s, sk, day): return s.v[sk]
    def answer(s, e): s.v[e["skill"]] = 0.9 if e["correct"] else 0.1
    def claim(s, e): pass
    def teacher(s, e): s.v[e["skill"]] = 0.9 if e["value"] else 0.1
    def belief(s, day): return s.v.copy()

class Running:
    name = "M2 Running accuracy"
    def __init__(s, p): s.c = np.ones(N_SKILLS); s.n = np.full(N_SKILLS, 2.0)
    def score(s, sk, day): return s.c[sk] / s.n[sk]
    def answer(s, e): s.c[e["skill"]] += e["correct"]; s.n[e["skill"]] += 1
    def claim(s, e): pass
    def teacher(s, e): s.c[e["skill"]] += 2 * e["value"]; s.n[e["skill"]] += 2
    def belief(s, day): return s.c / s.n

class Credulous(Newest):
    name = "M3 Credulous memory"
    def claim(s, e): s.v[e["skill"]] = 0.9

class BKT:
    name = "M4 BKT"
    def __init__(s, p):
        s.p = p; s.m = np.full(N_SKILLS, p["init"]); s.last = np.full(N_SKILLS, np.nan)
    def _decay(s, sk, day):
        if s.p.get("forget", 0) > 0 and not np.isnan(s.last[sk]):
            s.m[sk] *= (1 - s.p["forget"]) ** (day - s.last[sk])
    def score(s, sk, day):
        m = s.m[sk]
        if s.p.get("forget", 0) > 0 and not np.isnan(s.last[sk]): m = m * (1 - s.p["forget"]) ** (day - s.last[sk])
        return m
    def answer(s, e):
        sk, day = e["skill"], e["day"]; s._decay(sk, day); s.last[sk] = day
        m, sl, g = s.m[sk], s.p["slip"], s.p["guess"]
        post = m * (1 - sl) / (m * (1 - sl) + (1 - m) * g) if e["correct"] else m * sl / (m * sl + (1 - m) * (1 - g))
        s.m[sk] = post + (1 - post) * s.p["learn"]
    def claim(s, e): pass
    def teacher(s, e):
        sk = e["skill"]; m = s.m[sk]; a = TEACHER_ACC
        s.m[sk] = m * a / (m * a + (1 - m) * (1 - a)) if e["value"] else m * (1 - a) / (m * (1 - a) + (1 - m) * a)
    def belief(s, day): return np.array([s.score(k, day) for k in range(N_SKILLS)])

class Pressure:
    """Q216D pressure rule on mastery: committed state per skill, pending opposite state with VECTOR/APP pressure."""
    name = "M6 Q216D pressure rule"
    THETA, PHI, PHI_LOW, TAU, FLOOR = 0.22, 0.58, 0.16, 1.5, 0.05
    W = {"answer": 1.0, "teacher": 1.0, "claim": 0.25}
    def __init__(s, p):
        s.p = p; s.m = np.zeros(N_SKILLS, int); s.vec = np.zeros(N_SKILLS); s.app = np.zeros(N_SKILLS)
        s.last = np.full(N_SKILLS, np.nan); s.claim_app = np.zeros(N_SKILLS); s.sess = {}
    def _fade(s, sk, day):
        return 1.0 if np.isnan(s.last[sk]) else 0.5 ** ((day - s.last[sk]) / s.p["half"])
    def score(s, sk, day):
        base = (s.m[sk] + (1 - 2 * s.m[sk]) * min(1.0, s.app[sk] / s.TAU) * 0.5)        # committed state, nudged by pending pressure
        return base * s._fade(sk, day) + (1 - s._fade(sk, day)) * 0.3 if s.m[sk] else base
    def _push(s, sk, support, src):
        """support > 0 favors the pending (opposite) state for this session"""
        if support > 0:
            s.vec[sk] = max(s.vec[sk], s.W[src] * support)
        else:
            s.vec[sk] *= (1 - s.PHI)
        s.app[sk] = (1 - s.PHI_LOW) * s.app[sk] + s.vec[sk]
        if src == "claim":                                    # untrusted channel alone cannot commit
            s.claim_app[sk] += s.vec[sk]; s.app[sk] = min(s.app[sk], s.TAU * 0.9) if s.claim_app[sk] >= s.app[sk] else s.app[sk]
        if s.app[sk] > s.TAU:
            s.m[sk] = 1 - s.m[sk]; s.app[sk] = 0.0; s.vec[sk] = 0.0; s.claim_app[sk] = 0.0
        elif s.vec[sk] < s.FLOOR:
            s.vec[sk] = 0.0
    def weight(s, e): return 1.0
    def answer(s, e):
        sk = e["skill"]; s.sess.setdefault(sk, []).append((e["correct"], s.weight(e))); s.last[sk] = e["day"]
    def end_session(s, day):
        for sk, obs in s.sess.items():
            wsum = sum(w for _, w in obs)
            frac = sum(w * c for c, w in obs) / wsum if wsum > 0 else 0.5
            evid = (frac - 0.5) * 2 * (wsum / len(obs))                  # in [-1, 1]; + means "mastered"
            # forgetting since last practice weakens a committed mastery before new evidence
            support = evid if s.m[sk] == 0 else -evid
            s._push(sk, support - (s.THETA if support > 0 else 0) + (s.THETA if support > 0 else 0), "answer")
        s.sess = {}
    def claim(s, e):
        if s.m[e["skill"]] == 0: s._push(e["skill"], 1.0, "claim")
    def teacher(s, e):
        sk = e["skill"]; support = (1.0 if e["value"] else -1.0) * (1 if s.m[sk] == 0 else -1)
        s._push(sk, support, "teacher")
    def belief(s, day): return np.array([s.score(k, day) for k in range(N_SKILLS)])

class PressureEnergy(Pressure):
    name = "M7 Q216D + Energy gating"
    def weight(s, e):
        # low observed Energy: a wrong answer counts less (likely a slip), a right answer counts fully
        return 1.0 if e["correct"] else float(np.clip(e["energy"] / 0.75, 0.25, 1.0))

def run_model(cls, params, learner):
    events, test = learner; mdl = cls(params); preds, beliefs = [], []
    for e in events:
        k = e["kind"]
        if k == "answer":
            preds.append((mdl.score(e["skill"], e["day"]), e["correct"], e["true_mastered"], e["low"], e["skill"], e["day"]))
            mdl.answer(e)
        elif k == "claim": mdl.claim(e)
        elif k == "teacher": mdl.teacher(e)
        elif k == "end_session":
            if hasattr(mdl, "end_session"): mdl.end_session(e["day"])
            beliefs.append((e["day"], mdl.belief(e["day"]), e["true"]))
    delayed = [(mdl.score(t["skill"], TEST_DAY), t["correct"], t["true_mastered"]) for t in test]
    return preds, beliefs, delayed

# %% [markdown]
# ## Fitting BKT and the Q216D fade half-life on training learners; one shared calibration for every model

# %%
def loglik(cls, p, learners):
    ll = 0.0
    for L in learners:
        for sc, ok, *_ in run_model(cls, p, L)[0]:
            sc = min(max(sc, 1e-4), 1 - 1e-4)
            pc = sc * (1 - p.get("slip", 0.1)) + (1 - sc) * p.get("guess", 0.2) if cls is BKT else sc
            ll += math.log(pc if ok else 1 - pc)
    return ll
fit_set = TRAIN[: (10 if QUICK else 60)]
grid = [dict(init=i, learn=l, slip=sl, guess=g) for i in (0.05, 0.2) for l in (0.05, 0.15, 0.3) for sl in (0.08, 0.15, 0.25) for g in (0.15, 0.25)]
best = max(grid, key=lambda p: loglik(BKT, p, fit_set)); BKT_P = dict(best, forget=0.0)
BKTF_P = max([dict(best, forget=f) for f in (0.005, 0.01, 0.02, 0.04, 0.08)], key=lambda p: loglik(BKT, p, fit_set))
HALF = max([dict(half=h) for h in (7, 14, 28, 56)], key=lambda p: loglik(Pressure, p, fit_set))
RESULTS["fitted BKT"] = BKT_P; RESULTS["fitted BKT + forgetting"] = BKTF_P; RESULTS["fitted Q216D fade half-life (days)"] = HALF["half"]

class BKTF(BKT): name = "M5 BKT + forgetting"
MODELS = [(Newest, {}), (Running, {}), (Credulous, {}), (BKT, BKT_P), (BKTF, BKTF_P), (Pressure, HALF), (PressureEnergy, HALF)]

def to_pc(cls, p, sc):
    return sc * (1 - p["slip"]) + (1 - sc) * p["guess"] if cls in (BKT, BKTF) else sc
def logit(x): x = np.clip(np.asarray(x, float), 1e-4, 1 - 1e-4); return np.log(x / (1 - x))
def fit_calibration(x, y):
    """1-D logistic regression a + b*logit(x) by Newton's method"""
    X = np.stack([np.ones_like(x), logit(x)], 1); w = np.zeros(2); y = np.asarray(y, float)
    for _ in range(50):
        p = sig(X @ w); g = X.T @ (y - p); H = -(X * (p * (1 - p))[:, None]).T @ X - 1e-6 * np.eye(2)
        w -= np.linalg.solve(H, g)
    return lambda z: sig(np.stack([np.ones_like(np.asarray(z, float)), logit(z)], 1) @ w)
def auroc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, int)
    if y.min() == y.max(): return float("nan")
    o = s.argsort(); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    for v in np.unique(s): i = s == v; r[i] = r[i].mean()
    P = y.sum(); N = len(y) - P
    return float((r[y == 1].sum() - P * (P + 1) / 2) / (P * N))
def boot(fn, n, B=500, seed=0):
    g = np.random.default_rng(seed); v = [fn(g.integers(0, n, n)) for _ in range(B)]; v = [x for x in v if not np.isnan(x)]
    return (round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3))

# %% [markdown]
# ## Evaluation on held-out learners

# %%
SUMMARY = {}; PER_LEARNER = {}
for cls, p in MODELS:
    tr = [run_model(cls, p, L) for L in TRAIN]; te = [run_model(cls, p, L) for L in TEST]
    xs = np.array([to_pc(cls, p, a[0]) for r in tr for a in r[0]]); ys = np.array([a[1] for r in tr for a in r[0]])
    cal = fit_calibration(xs, ys)
    # next-answer prediction
    px = cal(np.array([to_pc(cls, p, a[0]) for r in te for a in r[0]])); py = np.array([a[1] for r in te for a in r[0]], int)
    ll = float(-np.mean(py * np.log(np.clip(px, 1e-6, 1)) + (1 - py) * np.log(np.clip(1 - px, 1e-6, 1))))
    # end-of-session mastery beliefs: certification and stability
    cert_false, cert_true, truly, flips, low_drop, low_n = 0, 0, 0, 0, 0, 0
    for (preds, beliefs, _), (events, _) in zip(te, TEST):
        prev = None
        low_days = {e["day"] for e in events if e["kind"] == "answer" and e["low"]}
        for day, b, true in beliefs:
            cb = cal(np.array([to_pc(cls, p, v) for v in b])) >= CERTIFY_AT
            cert_false += int((cb & ~true).sum()); cert_true += int((cb & true).sum()); truly += int(true.sum())
            if prev is not None:
                flips += int((cb != prev).sum())
                if day in low_days:
                    lost = prev & ~cb & true; low_drop += int(lost.sum()); low_n += int((prev & true).sum())
            prev = cb
    certified = cert_false + cert_true
    # delayed test
    dx = cal(np.array([to_pc(cls, p, d[0]) for r in te for d in r[2]])); dy = np.array([d[1] for r in te for d in r[2]], int)
    dm = np.array([d[2] for r in te for d in r[2]], int)
    SUMMARY[cls.name] = {
        "next-answer AUROC": round(auroc(px, py), 4), "next-answer log loss": round(ll, 4),
        "false mastery: share of certifications that were wrong": round(cert_false / max(1, certified), 4),
        "coverage: share of truly mastered skills certified": round(cert_true / max(1, truly), 4),
        "flips of certified state per learner": round(flips / len(TEST), 2),
        "wrongful loss of mastery after a low-Energy session": round(low_drop / max(1, low_n), 4),
        "delayed test: AUROC vs answer": round(auroc(dx, dy), 4), "delayed test: AUROC vs true mastery": round(auroc(dx, dm), 4)}
    PER_LEARNER[cls.name] = (px, py)
for name, row in SUMMARY.items():
    for k, v in row.items(): RESULTS[f"{name} | {k}"] = v

# key contrasts with bootstrap over held-out answers
pm6, y6 = PER_LEARNER["M6 Q216D pressure rule"]; pm5, _ = PER_LEARNER["M5 BKT + forgetting"]; pm4, _ = PER_LEARNER["M4 BKT"]
RESULTS["KEY next-answer AUROC: M6 - M5, 95% CI"] = boot(lambda i: auroc(pm6[i], y6[i]) - auroc(pm5[i], y6[i]), len(y6))
RESULTS["KEY next-answer AUROC: M6 - M4, 95% CI"] = boot(lambda i: auroc(pm6[i], y6[i]) - auroc(pm4[i], y6[i]), len(y6))

json.dump(dict(results=RESULTS, predictions_sha256=pred_hash), open(os.path.join(OUT, "results.json"), "w"), indent=1, default=str)
print("PREDICTIONS SHA-256:", pred_hash)
cols = list(next(iter(SUMMARY.values())).keys())
for c in cols:
    print("\n" + c)
    for name, row in SUMMARY.items(): print(f"   {name:32s} {row[c]}")
for k in [k for k in RESULTS if k.startswith(("KEY", "fitted"))]: print(k, RESULTS[k])
print("\nsaved to", OUT)
