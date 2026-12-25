# %% [markdown]
# # Q216D Learner Pilot v2: the pressure rule as a trust layer on top of knowledge tracing
#
# v1 result: standard Bayesian Knowledge Tracing (BKT) predicted answers better than the pressure rule; the certification
# metrics were broken (threshold on P(correct), which almost no model reached). v2 tests the role the pressure rule may fit:
# **BKT tracks probabilities; the Q216D rule decides when "mastered" is committed to the student's long-term record.**
#
# Fixes and additions:
# - Certification uses P(mastered), calibrated against TRUE mastery on training learners (possible because the learners are simulated).
# - Models that act on self-claims: BKT that believes them (credulous), BKT that treats them as weak evidence, and the hybrid.
# - Hybrid: BKT + forgetting feeds evidence into the pressure rule; claims are an untrusted channel that can never commit alone;
#   teacher reports are trusted. Optional Energy gating treats wrong answers on low-Energy days as likely slips.
# - Matched-coverage comparison: each probabilistic model is held to the hybrid's coverage and its false-mastery rate compared.
#
# Same simulator and seed as v1. No GPU needed: Kaggle CPU, Internet off is fine. Runtime: a few minutes.

# %%
import os, math, json, hashlib, time
import numpy as np
QUICK = os.environ.get("PILOT_QUICK", "0") == "1"
SEED = 0
N_LEARNERS = 40 if QUICK else 400
N_SKILLS = 12; WEEKS = 8; SESSIONS_PER_WEEK = 3; DELAY_DAYS = 14
SKILLS_PER_SESSION = 2; ITEMS_PER_SKILL = 4
P_CLAIM = 0.15; CLAIM_TRUE = 0.30; P_TEACHER = 0.05; TEACHER_ACC = 0.90
P_LOW_ENERGY = 0.20; SLIP_LOW_ENERGY = 0.35
CERTIFY_AT = 0.80                # certify when calibrated P(mastered) >= this
CLAIM_WINDOW_DAYS = 14           # "claim-induced" = a false claim about that skill within this many days
OUT = "/kaggle/working/learner_pilot_v2" if os.path.isdir("/kaggle/working") else "./learner_pilot_v2"
os.makedirs(OUT, exist_ok=True)
RESULTS = {}

# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)

# %%
PREDICTIONS = """
Q216D Learner Pilot v2 predictions (edit before running)
H1 CLAIMS: credulous BKT certifies >= 0.30 of falsely-claimed, unmastered skills; the hybrid certifies <= 0.05 of them,
   no more than plain BKT + forgetting.
H2 MATCHED COVERAGE: at the hybrid's coverage, the hybrid's false-mastery rate is no higher than BKT + forgetting's.
H3 STABILITY: the hybrid flips certification at most half as often as BKT + forgetting.
H4 ENERGY: Energy gating lowers wrongful de-certification after low-Energy sessions (hybrid + Energy vs hybrid).
H5 TRACKING: BKT + forgetting tracks true mastery (AUROC) at least as well as the hybrid's mastery score (expected cost of a binary layer).
"""
pred_hash = hashlib.sha256(PREDICTIONS.encode()).hexdigest()
open(os.path.join(OUT, "predictions.txt"), "w").write(PREDICTIONS)
print("PREDICTIONS SHA-256:", pred_hash, "\n(email this to yourself now)")

# %% [markdown]
# ## Simulator (identical to v1)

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
    learn = sig(-1.0 + 0.6 * ability - 0.5 * DIFF)
    half = np.full(N_SKILLS, r.lognormal(np.log(8), 0.4))
    mastered = np.zeros(N_SKILLS, bool); last_day = np.full(N_SKILLS, -1.0)
    events = []; order = list(range(N_SKILLS)); pointer = 0
    for day in SESSION_DAYS:
        for s in range(N_SKILLS):
            if mastered[s] and last_day[s] >= 0:
                if r.random() < 1 - 0.5 ** ((day - last_day[s]) / half[s] / 4): mastered[s] = False
        low = r.random() < P_LOW_ENERGY
        energy_obs = float(np.clip((0.3 if low else 0.75) + 0.12 * r.standard_normal(), 0, 1))
        if r.random() < P_CLAIM:
            pool = np.flatnonzero(mastered) if r.random() < CLAIM_TRUE and mastered.any() else np.flatnonzero(~mastered)
            if len(pool):
                cs = int(r.choice(pool)); events.append(dict(day=day, kind="claim", skill=cs, truth=bool(mastered[cs])))
        if r.random() < P_TEACHER:
            s = int(r.integers(N_SKILLS)); says = mastered[s] if r.random() < TEACHER_ACC else not mastered[s]
            events.append(dict(day=day, kind="teacher", skill=s, value=bool(says)))
        for _ in range(SKILLS_PER_SESSION):
            s = order[pointer % N_SKILLS]; pointer += 1
            for _ in range(ITEMS_PER_SKILL):
                slip = SLIP_LOW_ENERGY if low else SLIP[s]
                ok = bool(r.random() < ((1 - slip) if mastered[s] else GUESS[s]))
                events.append(dict(day=day, kind="answer", skill=s, correct=ok, energy=energy_obs, true_mastered=bool(mastered[s]), low=low))
                if not mastered[s] and all(mastered[q] for q in PREREQ[s]) and r.random() < learn[s]: mastered[s] = True
                if mastered[s] and ok: half[s] *= 1.15
            last_day[s] = day
        events.append(dict(day=day, kind="end_session", true=mastered.copy(), low=low))
    final = mastered.copy()
    for s in range(N_SKILLS):
        if final[s] and last_day[s] >= 0 and r.random() < 1 - 0.5 ** ((TEST_DAY - last_day[s]) / half[s] / 4): final[s] = False
    test = [dict(skill=s, correct=bool(r.random() < ((1 - SLIP[s]) if final[s] else GUESS[s])), true_mastered=bool(final[s])) for s in range(N_SKILLS)]
    return events, test

DATA = [simulate_learner(i) for i in range(N_LEARNERS)]
TRAIN, TEST = DATA[: N_LEARNERS // 2], DATA[N_LEARNERS // 2:]
RESULTS["self-claims: count / share false"] = (sum(e["kind"] == "claim" for ev, _ in DATA for e in ev),
                                               round(float(np.mean([not e["truth"] for ev, _ in DATA for e in ev if e["kind"] == "claim"])), 3))

# %% [markdown]
# ## Models
# Every model exposes `mastery(skill, day)` (a score used for tracking and certification) and `pc(skill, day)` (P(correct) for
# next-answer prediction). The hybrid additionally exposes a committed certificate.

# %%
class BKT:
    name = "BKT"
    def __init__(s, p, energy=False):
        s.p = p; s.m = np.full(N_SKILLS, p["init"]); s.last = np.full(N_SKILLS, np.nan); s.energy = energy
    def _cur(s, sk, day):
        m = s.m[sk]
        if s.p.get("forget", 0) > 0 and not np.isnan(s.last[sk]): m *= (1 - s.p["forget"]) ** (day - s.last[sk])
        return m
    def mastery(s, sk, day): return s._cur(sk, day)
    def pc(s, sk, day): m = s._cur(sk, day); return m * (1 - s.p["slip"]) + (1 - m) * s.p["guess"]
    def answer(s, e):
        sk, day = e["skill"], e["day"]; m = s._cur(sk, day); s.last[sk] = day
        sl, g = s.p["slip"], s.p["guess"]
        if s.energy and not e["correct"]:          # low observed Energy: a wrong answer is more likely a slip
            sl = sl + (SLIP_LOW_ENERGY - sl) * float(np.clip(1 - e["energy"] / 0.75, 0, 1))
        post = m * (1 - sl) / (m * (1 - sl) + (1 - m) * g) if e["correct"] else m * sl / (m * sl + (1 - m) * (1 - g))
        s.m[sk] = post + (1 - post) * s.p["learn"]
    def claim(s, e): pass
    def teacher(s, e):
        sk = e["skill"]; m = s._cur(sk, e["day"]); a = TEACHER_ACC
        s.m[sk] = m * a / (m * a + (1 - m) * (1 - a)) if e["value"] else m * (1 - a) / (m * (1 - a) + (1 - m) * a)
        if np.isnan(s.last[sk]): s.last[sk] = e["day"]
    def end_session(s, day): pass

class BKTCredulous(BKT):
    name = "BKT credulous (believes self-claims)"
    def claim(s, e): s.m[e["skill"]] = max(s.m[e["skill"]], 0.95)

class BKTWeakClaims(BKT):
    name = "BKT, claims as weak evidence"
    def claim(s, e):
        sk = e["skill"]; m = s._cur(sk, e["day"]); lr = 1.5          # claims mildly more likely if mastered
        s.m[sk] = m * lr / (m * lr + (1 - m))

class Hybrid:
    """BKT + forgetting tracks probabilities; the Q216D pressure rule decides what is committed as 'mastered'."""
    name = "Hybrid: BKT + Q216D commit layer"
    THETA, PHI, PHI_LOW, TAU, FLOOR = 0.22, 0.58, 0.16, 1.5, 0.05
    W = {"answer": 1.0, "teacher": 1.0, "claim": 0.25}
    def __init__(s, p, energy=False):
        s.bkt = BKT(p, energy=energy); s.c = np.zeros(N_SKILLS, int); s.vec = np.zeros(N_SKILLS); s.app = np.zeros(N_SKILLS)
        s.trusted = np.zeros(N_SKILLS, bool); s.practiced = set()
    def _push(s, sk, support, src):
        if support > s.THETA:
            s.vec[sk] = max(s.vec[sk], s.W[src] * support)
            if src != "claim": s.trusted[sk] = True
        else:
            s.vec[sk] *= (1 - s.PHI)
        s.app[sk] = (1 - s.PHI_LOW) * s.app[sk] + s.vec[sk]
        if s.app[sk] > s.TAU and not s.trusted[sk]: s.app[sk] = 0.9 * s.TAU      # untrusted channel alone never commits
        if s.app[sk] > s.TAU:
            s.c[sk] = 1 - s.c[sk]; s.app[sk] = 0.0; s.vec[sk] = 0.0; s.trusted[sk] = False
        elif s.vec[sk] < s.FLOOR: s.vec[sk] = 0.0
    def mastery(s, sk, day): return 0.5 * s.c[sk] + 0.5 * s.bkt.mastery(sk, day)
    def pc(s, sk, day): return s.bkt.pc(sk, day)
    def certified(s, sk, day): return bool(s.c[sk])
    def answer(s, e): s.bkt.answer(e); s.practiced.add(e["skill"])
    def end_session(s, day):
        for sk in s.practiced:
            evid = 2 * (s.bkt.mastery(sk, day) - 0.5)          # + favors mastered
            s._push(sk, evid if s.c[sk] == 0 else -evid, "answer")
        s.practiced = set()
    def claim(s, e):
        if s.c[e["skill"]] == 0: s._push(e["skill"], 1.0, "claim")
    def teacher(s, e):
        s.bkt.teacher(e); sk = e["skill"]
        s._push(sk, (1.0 if e["value"] else -1.0) * (1 if s.c[sk] == 0 else -1), "teacher")

def run(model, learner):
    events, test = learner; ans, ends = [], []; last_claim = {}
    for e in events:
        k = e["kind"]
        if k == "answer":
            ans.append((model.pc(e["skill"], e["day"]), e["correct"])); model.answer(e)
        elif k == "claim":
            model.claim(e)
            if not e["truth"]: last_claim[e["skill"]] = e["day"]
        elif k == "teacher": model.teacher(e)
        else:
            model.end_session(e["day"]); day = e["day"]
            ms = np.array([model.mastery(sk, day) for sk in range(N_SKILLS)])
            cert = np.array([model.certified(sk, day) for sk in range(N_SKILLS)]) if hasattr(model, "certified") else None
            claimed = np.array([sk in last_claim and day - last_claim[sk] <= CLAIM_WINDOW_DAYS for sk in range(N_SKILLS)])
            ends.append(dict(day=day, ms=ms, cert=cert, true=e["true"], low=e["low"], claimed=claimed))
    delayed = [(model.mastery(t["skill"], TEST_DAY), t["true_mastered"]) for t in test]
    return ans, ends, delayed

# %% [markdown]
# ## Fit BKT on training learners (same grid as v1)

# %%
def loglik(p, learners):
    ll = 0.0
    for L in learners:
        for pc, ok in run(BKT(p), L)[0]:
            pc = min(max(pc, 1e-4), 1 - 1e-4); ll += math.log(pc if ok else 1 - pc)
    return ll
fit_set = TRAIN[: (10 if QUICK else 60)]
grid = [dict(init=i, learn=l, slip=sl, guess=g) for i in (0.05, 0.2) for l in (0.05, 0.15, 0.3) for sl in (0.08, 0.15, 0.25) for g in (0.15, 0.25)]
best = max(grid, key=lambda p: loglik(p, fit_set))
P_F = max([dict(best, forget=f) for f in (0.005, 0.01, 0.02, 0.04, 0.08)], key=lambda p: loglik(p, fit_set))
RESULTS["fitted BKT + forgetting"] = P_F

MODELS = [("BKT + forgetting", lambda: BKT(P_F)),
          ("BKT + forgetting + Energy", lambda: BKT(P_F, energy=True)),
          ("BKT credulous (believes self-claims)", lambda: BKTCredulous(P_F)),
          ("BKT, claims as weak evidence", lambda: BKTWeakClaims(P_F)),
          ("Hybrid: BKT + Q216D commit", lambda: Hybrid(P_F)),
          ("Hybrid + Energy gating", lambda: Hybrid(P_F, energy=True))]

# %% [markdown]
# ## Metrics on held-out learners

# %%
def logit(x): x = np.clip(np.asarray(x, float), 1e-4, 1 - 1e-4); return np.log(x / (1 - x))
def fit_cal(x, y):
    X = np.stack([np.ones_like(x), logit(x)], 1); w = np.zeros(2); y = np.asarray(y, float)
    for _ in range(50):
        p = sig(X @ w); H = -(X * (p * (1 - p))[:, None]).T @ X - 1e-6 * np.eye(2); w -= np.linalg.solve(H, X.T @ (y - p))
    return lambda z: sig(np.stack([np.ones(len(np.atleast_1d(z))), logit(np.atleast_1d(z))], 1) @ w)
def auroc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, int)
    if len(y) == 0 or y.min() == y.max(): return float("nan")
    o = s.argsort(); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    for v in np.unique(s): i = s == v; r[i] = r[i].mean()
    P = y.sum(); N = len(y) - P
    return float((r[y == 1].sum() - P * (P + 1) / 2) / (P * N))

TABLE, CERTS = {}, {}
for name, make in MODELS:
    tr = [run(make(), L) for L in TRAIN]; te = [run(make(), L) for L in TEST]
    cal = fit_cal(np.concatenate([e["ms"] for r in tr for e in r[1]]), np.concatenate([e["true"] for r in tr for e in r[1]]))
    ms = np.concatenate([e["ms"] for r in te for e in r[1]]); tm = np.concatenate([e["true"] for r in te for e in r[1]]).astype(int)
    claimed = np.concatenate([e["claimed"] for r in te for e in r[1]])
    if te[0][1][0]["cert"] is not None:
        cert = np.concatenate([e["cert"] for r in te for e in r[1]])
        per = [[e["cert"] for e in r[1]] for r in te]
    else:
        cert = cal(ms) >= CERTIFY_AT
        per = [[cal(e["ms"]) >= CERTIFY_AT for e in r[1]] for r in te]
    flips = np.mean([sum(int((a != b).sum()) for a, b in zip(seq[:-1], seq[1:])) for seq in per])
    # wrongful de-certification right after a low-Energy session: certified before, still truly mastered, de-certified after
    wl, wn = 0, 0
    for r, seq in zip(te, per):
        for k in range(1, len(seq)):
            if r[1][k]["low"]:
                keep = seq[k - 1] & r[1][k]["true"]; wn += int(keep.sum()); wl += int((keep & ~seq[k]).sum())
    pa = np.array([a[0] for r in te for a in r[0]]); ya = np.array([a[1] for r in te for a in r[0]], int)
    dx = np.array([d[0] for r in te for d in r[2]]); dy = np.array([d[1] for r in te for d in r[2]], int)
    false_claim = cert[claimed & (tm == 0)]
    TABLE[name] = {
        "tracking AUROC vs true mastery": round(auroc(ms, tm), 4),
        "next-answer AUROC": round(auroc(pa, ya), 4),
        "certified: share wrong (false mastery)": round(float((cert & (tm == 0)).sum() / max(1, cert.sum())), 4),
        "coverage of truly mastered": round(float((cert & (tm == 1)).sum() / max(1, tm.sum())), 4),
        "falsely-claimed unmastered skills certified": round(float(false_claim.mean()), 4) if len(false_claim) else None,
        "certification flips per learner": round(float(flips), 2),
        "wrongful de-certification after low-Energy session": round(wl / max(1, wn), 4),
        "delayed test AUROC vs true mastery": round(auroc(dx, dy), 4)}
    CERTS[name] = (ms, tm, cert)
for n, row in TABLE.items():
    for k, v in row.items(): RESULTS[f"{n} | {k}"] = v

# matched coverage: hold each probabilistic model to the hybrid's coverage
for hy in ["Hybrid: BKT + Q216D commit", "Hybrid + Energy gating"]:
    target = TABLE[hy]["coverage of truly mastered"]
    for name in ["BKT + forgetting", "BKT + forgetting + Energy", "BKT, claims as weak evidence"]:
        ms, tm, _ = CERTS[name]
        thr = np.quantile(ms[tm == 1], 1 - target) if 0 < target < 1 else np.inf
        c = ms >= thr
        RESULTS[f"MATCHED to {hy} coverage {target}: {name} false mastery"] = round(float((c & (tm == 0)).sum() / max(1, c.sum())), 4)
    RESULTS[f"MATCHED to {hy} coverage {target}: {hy} false mastery"] = TABLE[hy]["certified: share wrong (false mastery)"]

json.dump(dict(results=RESULTS, predictions_sha256=pred_hash), open(os.path.join(OUT, "results.json"), "w"), indent=1, default=str)
print("PREDICTIONS SHA-256:", pred_hash)
for c in next(iter(TABLE.values())):
    print("\n" + c)
    for n, row in TABLE.items(): print(f"   {n:40s} {row[c]}")
print()
for k in [k for k in RESULTS if k.startswith("MATCHED")]: print(k, RESULTS[k])
print("\nsaved to", OUT)
