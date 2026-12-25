# %% [markdown]
# # Q216D Learner Pilot v4: fair confirmation run
#
# Why v4: an audit of v3 found the test design was tilted, not the commit rule.
# - The v3 practice schedule was sparse: each skill came up every 14 days, 4 times in total, so few masteries could ever be confirmed.
# - BKT and the hybrid were not tuned equally, and v3's "matched coverage" threshold was set using test labels.
# - Post-hoc diagnostics on the OLD seed (disclosed here) suggested that under weekly practice the asymmetric hybrid is
#   competitive with BKT on false mastery and much more stable. v4 checks that on fresh data.
#
# v4 design, fixed before the run:
# - Fresh random seed (2026) and fresh learners.
# - Two schedules: WEEKLY (4 skills per session, each skill about once a week) is the main test;
#   SPARSE (2 per session, as in v3) is a stress test.
# - Finer BKT parameter grid.
# - Every certifier is tuned on TRAINING learners only, to the same training coverage target
#   (weekly 0.65, sparse 0.40), choosing the setting with the lowest training false mastery that reaches the target:
#   BKT threshold; hysteresis grant/revoke; hybrid grant threshold, revoke threshold and expiry.
# - Test learners are used once, for the reported numbers. 95% bootstrap CIs over test learners.
#
# No GPU needed: Kaggle CPU, Internet off. Runtime: roughly 5-15 minutes.

# %%
import os, math, json, hashlib, time
import numpy as np
QUICK = os.environ.get("PILOT_QUICK", "0") == "1"
SEED = 2026; LEARNER_SEED_OFFSET = 50000
N_LEARNERS = 40 if QUICK else 400
N_BOOT = 200 if QUICK else 2000
N_SKILLS = 12; WEEKS = 8; SESSIONS_PER_WEEK = 3; DELAY_DAYS = 14; ITEMS_PER_SKILL = 4
SCHEDULES = {"weekly": dict(skills_per_session=4, coverage_target=0.65),
             "sparse": dict(skills_per_session=2, coverage_target=0.40)}
P_CLAIM = 0.15; CLAIM_TRUE = 0.30; P_TEACHER = 0.05; TEACHER_ACC = 0.90
P_LOW_ENERGY = 0.20; SLIP_LOW_ENERGY = 0.35
CLAIM_WINDOW_DAYS = 14
OUT = "/kaggle/working/learner_pilot_v4" if os.path.isdir("/kaggle/working") else "./learner_pilot_v4"
os.makedirs(OUT, exist_ok=True)
RESULTS = {}
T0 = time.time()

# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)
# "Hybrid" below means the tuned BKT + Q216D commit layer WITHOUT the Energy channel. Its Energy variant is reported too.

# %%
PREDICTIONS = """
Q216D Learner Pilot v4 predictions (written before the run; fresh seed 2026)
Disclosure: post-hoc diagnostics on the v3 seed suggested the hybrid is competitive under weekly practice.
All tuning on training learners only, to equal training coverage (weekly 0.65, sparse 0.40).
H1 WEEKLY FALSE MASTERY: hybrid minus BKT + forgetting false mastery has point estimate <= 0 and its 95% CI includes 0
   or lies below it.
H2 WEEKLY BAD DAYS: hybrid wrongful de-certification after low-Energy sessions is <= half of BKT's and <= half of
   hysteresis's.
H3 WEEKLY STABILITY: hybrid flips per learner are lower than BKT's (95% CI of the difference below 0).
H4 WEEKLY SIMPLE ALTERNATIVE: no clear false-mastery difference between hysteresis and hybrid (95% CI includes 0).
H5 SPARSE STRESS TEST: hybrid false mastery is higher than BKT's (point estimate > 0).
H6 CLAIMS (both schedules): BKT, hysteresis and hybrid certify <= 0.05 of falsely-claimed unmastered skills;
   credulous BKT >= 0.15.
"""
pred_hash = hashlib.sha256(PREDICTIONS.encode()).hexdigest()
open(os.path.join(OUT, "predictions.txt"), "w").write(PREDICTIONS)
print("PREDICTIONS SHA-256:", pred_hash, "\n(email this to yourself now)")

# %% [markdown]
# ## Simulator (same learner model as v1-v3; skills per session is now a parameter)

# %%
rng = np.random.default_rng(SEED)
PREREQ = {i: ([i - 1] if i >= 1 else []) + ([i - 2] if i >= 2 and i % 3 == 0 else []) for i in range(N_SKILLS)}
DIFF = rng.uniform(-0.8, 0.8, N_SKILLS)
GUESS = np.clip(0.2 + 0.05 * rng.standard_normal(N_SKILLS), 0.1, 0.3)
SLIP = np.clip(0.1 + 0.03 * rng.standard_normal(N_SKILLS), 0.05, 0.2)
SESSION_DAYS = [w * 7 + d for w in range(WEEKS) for d in (0, 2, 4)][: WEEKS * SESSIONS_PER_WEEK]
TEST_DAY = SESSION_DAYS[-1] + DELAY_DAYS
sig = lambda x: 1 / (1 + np.exp(-x))

def simulate_learner(lid, sps):
    r = np.random.default_rng(LEARNER_SEED_OFFSET + lid)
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
        for _ in range(sps):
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

# %% [markdown]
# ## Models
# Every model exposes `mastery(skill, day)`, `pc(skill, day)` and `certified(skill, day)`.

# %%
class BKT:
    def __init__(s, p, energy=False, thr=0.8):
        s.p = p; s.m = np.full(N_SKILLS, p["init"]); s.last = np.full(N_SKILLS, np.nan); s.energy = energy; s.thr = thr
    def _cur(s, sk, day):
        m = s.m[sk]
        if s.p.get("forget", 0) > 0 and not np.isnan(s.last[sk]): m *= (1 - s.p["forget"]) ** (day - s.last[sk])
        return m
    def mastery(s, sk, day): return s._cur(sk, day)
    def pc(s, sk, day): m = s._cur(sk, day); return m * (1 - s.p["slip"]) + (1 - m) * s.p["guess"]
    def certified(s, sk, day): return s.mastery(sk, day) >= s.thr
    def answer(s, e):
        sk, day = e["skill"], e["day"]; m = s._cur(sk, day); s.last[sk] = day
        sl, g = s.p["slip"], s.p["guess"]
        if s.energy and not e["correct"]:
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
    def claim(s, e): s.m[e["skill"]] = max(s.m[e["skill"]], 0.95)

class BKTHysteresis(BKT):
    def __init__(s, p, energy=False, grant=0.8, revoke=0.6):
        super().__init__(p, energy); s.cert = np.zeros(N_SKILLS, bool); s.grant, s.revoke = grant, revoke
    def end_session(s, day):
        for sk in range(N_SKILLS):
            m = s.mastery(sk, day)
            if not s.cert[sk] and m >= s.grant: s.cert[sk] = True
            elif s.cert[sk] and m < s.revoke: s.cert[sk] = False
    def certified(s, sk, day): return bool(s.cert[sk])

class Hybrid:
    """BKT + forgetting tracks probabilities; the Q216D pressure rule decides what is committed as 'mastered'."""
    THETA, PHI, PHI_LOW, FLOOR = 0.22, 0.58, 0.16, 0.05
    W = {"answer": 1.0, "teacher": 1.0, "claim": 0.25}
    def __init__(s, p, energy=False, tau_up=1.5, tau_down=0.6, expire=None):
        s.bkt = BKT(p, energy=energy); s.c = np.zeros(N_SKILLS, int); s.vec = np.zeros(N_SKILLS); s.app = np.zeros(N_SKILLS)
        s.trusted = np.zeros(N_SKILLS, bool); s.practiced = set()
        s.tau_up, s.tau_down, s.expire = tau_up, tau_down, expire; s.lastp = np.full(N_SKILLS, -1e9)
    def _tau(s, sk): return s.tau_up if s.c[sk] == 0 else s.tau_down
    def _push(s, sk, support, src):
        if support > s.THETA:
            s.vec[sk] = max(s.vec[sk], s.W[src] * support)
            if src != "claim": s.trusted[sk] = True
        else:
            s.vec[sk] *= (1 - s.PHI)
        s.app[sk] = (1 - s.PHI_LOW) * s.app[sk] + s.vec[sk]
        t = s._tau(sk)
        if s.app[sk] > t and not s.trusted[sk]: s.app[sk] = 0.9 * t      # untrusted channel alone never commits
        if s.app[sk] > t:
            s.c[sk] = 1 - s.c[sk]; s.app[sk] = 0.0; s.vec[sk] = 0.0; s.trusted[sk] = False
        elif s.vec[sk] < s.FLOOR: s.vec[sk] = 0.0
    def mastery(s, sk, day): return 0.5 * s.c[sk] + 0.5 * s.bkt.mastery(sk, day)
    def pc(s, sk, day): return s.bkt.pc(sk, day)
    def certified(s, sk, day): return bool(s.c[sk]) and (s.expire is None or day - s.lastp[sk] <= s.expire)
    def answer(s, e): s.bkt.answer(e); s.practiced.add(e["skill"]); s.lastp[e["skill"]] = e["day"]
    def end_session(s, day):
        for sk in s.practiced:
            evid = 2 * (s.bkt.mastery(sk, day) - 0.5)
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
            cert = np.array([model.certified(sk, day) for sk in range(N_SKILLS)])
            claimed = np.array([sk in last_claim and day - last_claim[sk] <= CLAIM_WINDOW_DAYS for sk in range(N_SKILLS)])
            ends.append(dict(day=day, ms=ms, cert=cert, true=e["true"], low=e["low"], claimed=claimed))
    delayed = [(model.mastery(t["skill"], TEST_DAY), t["true_mastered"]) for t in test]
    return ans, ends, delayed

# %% [markdown]
# ## Metrics helpers

# %%
def auroc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, int)
    if len(y) == 0 or y.min() == y.max(): return float("nan")
    o = s.argsort(); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    for v in np.unique(s): i = s == v; r[i] = r[i].mean()
    P = y.sum(); N = len(y) - P
    return float((r[y == 1].sum() - P * (P + 1) / 2) / (P * N))

def per_learner(runs):
    """Per-learner counts used for pooled metrics and bootstrap CIs."""
    rows = []
    for r in runs:
        ends = r[1]
        cert = np.stack([e["cert"] for e in ends]); true = np.stack([e["true"] for e in ends]); claimed = np.stack([e["claimed"] for e in ends])
        flips = int((cert[1:] != cert[:-1]).sum())
        wl = wn = 0
        for k in range(1, len(ends)):
            if ends[k]["low"]:
                keep = cert[k - 1] & true[k]; wn += int(keep.sum()); wl += int((keep & ~cert[k]).sum())
        fc = claimed & ~true
        rows.append(dict(cw=int((cert & ~true).sum()), cn=int(cert.sum()), ct=int((cert & true).sum()), tn=int(true.sum()),
                         flips=flips, wl=wl, wn=wn, fcc=int((cert & fc).sum()), fcn=int(fc.sum())))
    return {k: np.array([row[k] for row in rows]) for k in rows[0]}

def fm(c):  return c["cw"].sum() / max(1, c["cn"].sum())
def cov(c): return c["ct"].sum() / max(1, c["tn"].sum())
def wdc(c): return c["wl"].sum() / max(1, c["wn"].sum())

BOOT_RNG = np.random.default_rng(SEED + 7)
def boot_diff(ca, cb, f):
    n = len(ca["cw"]); d = []
    for _ in range(N_BOOT):
        i = BOOT_RNG.integers(0, n, n)
        d.append(f({k: v[i] for k, v in ca.items()}) - f({k: v[i] for k, v in cb.items()}))
    return round(float(f(ca) - f(cb)), 4), [round(float(np.quantile(d, 0.025)), 4), round(float(np.quantile(d, 0.975)), 4)]
flips_mean = lambda c: c["flips"].mean()

def tune(make_fn, configs, train, target):
    """Lowest training false mastery among configs reaching the training coverage target; else highest coverage."""
    scored = []
    for cfg in configs:
        c = per_learner([run(make_fn(cfg), L) for L in train]); scored.append((cfg, fm(c), cov(c)))
    ok = [x for x in scored if x[2] >= target]
    best = min(ok, key=lambda x: x[1]) if ok else max(scored, key=lambda x: x[2])
    return best[0], dict(train_false_mastery=round(best[1], 4), train_coverage=round(best[2], 4), reached_target=bool(ok))

# %% [markdown]
# ## Run both schedules: fit BKT, tune every certifier on training learners, evaluate once on test learners

# %%
GRID = [dict(init=i, learn=l, slip=sl, guess=g) for i in (0.02, 0.05, 0.2) for l in (0.02, 0.05, 0.1, 0.2)
        for sl in (0.05, 0.1, 0.15, 0.25) for g in (0.1, 0.2, 0.3)]
FORGETS = (0.0, 0.005, 0.01, 0.02, 0.04, 0.08)
BKT_THRS = [round(x, 3) for x in np.arange(0.30, 0.99, 0.025)]
HYST_CFGS = [(g, g - d) for g in (0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95) for d in (0.1, 0.2, 0.3)]
HYB_CFGS = [(u, d, x) for u in (0.6, 0.9, 1.2, 1.5, 2.0) for d in (0.3, 0.6, 0.9) for x in (None, 10)]
if QUICK:
    GRID = GRID[::9]; BKT_THRS = BKT_THRS[::4]; HYST_CFGS = HYST_CFGS[::5]; HYB_CFGS = HYB_CFGS[::5]

def loglik(p, learners):
    ll = 0.0
    for L in learners:
        for pc, ok in run(BKT(p), L)[0]:
            pc = min(max(pc, 1e-4), 1 - 1e-4); ll += math.log(pc if ok else 1 - pc)
    return ll

SUMMARY = {}
for sched, cfg in SCHEDULES.items():
    sps, target = cfg["skills_per_session"], cfg["coverage_target"]
    DATA = [simulate_learner(i, sps) for i in range(N_LEARNERS)]
    TRAIN, TEST = DATA[: N_LEARNERS // 2], DATA[N_LEARNERS // 2:]
    fit_set = TRAIN[: (10 if QUICK else 60)]
    best = max(GRID, key=lambda p: loglik(p, fit_set))
    P_F = max([dict(best, forget=f) for f in FORGETS], key=lambda p: loglik(p, fit_set))
    edges = [k for k, vals in dict(init=(0.02, 0.2), learn=(0.02, 0.2), slip=(0.05, 0.25), guess=(0.1, 0.3), forget=(0.0, 0.08)).items() if P_F[k] in vals]
    RESULTS[f"{sched} | fitted BKT + forgetting"] = P_F
    RESULTS[f"{sched} | fitted parameters at a grid edge"] = edges
    print(f"[{sched}] fitted {P_F}  (edges: {edges})  {time.time() - T0:.0f}s")

    tuned = {}
    thr, info = tune(lambda t: BKT(P_F, thr=t), BKT_THRS, TRAIN, target); tuned["BKT + forgetting"] = (lambda t=thr: BKT(P_F, thr=t), dict(threshold=thr, **info))
    thr, info = tune(lambda t: BKTCredulous(P_F, thr=t), BKT_THRS, TRAIN, target); tuned["BKT credulous (believes self-claims)"] = (lambda t=thr: BKTCredulous(P_F, thr=t), dict(threshold=thr, **info))
    hc, info = tune(lambda c: BKTHysteresis(P_F, grant=c[0], revoke=c[1]), HYST_CFGS, TRAIN, target)
    tuned["BKT + hysteresis"] = (lambda c=hc: BKTHysteresis(P_F, grant=c[0], revoke=c[1]), dict(grant=hc[0], revoke=round(hc[1], 3), **info))
    yc, info = tune(lambda c: Hybrid(P_F, tau_up=c[0], tau_down=c[1], expire=c[2]), HYB_CFGS, TRAIN, target)
    tuned["Hybrid"] = (lambda c=yc: Hybrid(P_F, tau_up=c[0], tau_down=c[1], expire=c[2]), dict(tau_up=yc[0], tau_down=yc[1], expire=yc[2], **info))
    tuned["Hybrid + Energy (same settings)"] = (lambda c=yc: Hybrid(P_F, energy=True, tau_up=c[0], tau_down=c[1], expire=c[2]), dict(same_as="Hybrid"))
    print(f"[{sched}] tuning done  {time.time() - T0:.0f}s")

    C, TAB = {}, {}
    for name, (make, info) in tuned.items():
        te = [run(make(), L) for L in TEST]; c = per_learner(te); C[name] = c
        ms = np.concatenate([e["ms"] for r in te for e in r[1]]); tm = np.concatenate([e["true"] for r in te for e in r[1]]).astype(int)
        pa = np.array([a[0] for r in te for a in r[0]]); ya = np.array([a[1] for r in te for a in r[0]], int)
        dx = np.array([d[0] for r in te for d in r[2]]); dy = np.array([d[1] for r in te for d in r[2]], int)
        TAB[name] = {"tuned on training learners": info,
                     "false mastery (share of certified that are wrong)": round(float(fm(c)), 4),
                     "coverage of truly mastered": round(float(cov(c)), 4),
                     "certification flips per learner": round(float(flips_mean(c)), 2),
                     "wrongful de-certification after low-Energy session": round(float(wdc(c)), 4),
                     "falsely-claimed unmastered skills certified": round(float(c["fcc"].sum() / max(1, c["fcn"].sum())), 4),
                     "tracking AUROC vs true mastery": round(auroc(ms, tm), 4),
                     "next-answer AUROC": round(auroc(pa, ya), 4),
                     "delayed test AUROC": round(auroc(dx, dy), 4)}
    H, B, Y = C["Hybrid"], C["BKT + forgetting"], C["BKT + hysteresis"]
    TAB["COMPARISONS (point estimate, 95% bootstrap CI over test learners)"] = {
        "false mastery: Hybrid - BKT": boot_diff(H, B, fm),
        "false mastery: Hysteresis - Hybrid": boot_diff(Y, H, fm),
        "false mastery: Hybrid+Energy - BKT": boot_diff(C["Hybrid + Energy (same settings)"], B, fm),
        "coverage: Hybrid - BKT": boot_diff(H, B, cov),
        "coverage: Hybrid - Hysteresis": boot_diff(H, Y, cov),
        "flips per learner: Hybrid - BKT": boot_diff(H, B, flips_mean),
        "flips per learner: Hybrid - Hysteresis": boot_diff(H, Y, flips_mean),
        "wrongful de-certification: Hybrid - BKT": boot_diff(H, B, wdc),
        "wrongful de-certification: Hybrid - Hysteresis": boot_diff(H, Y, wdc)}
    SUMMARY[sched] = TAB
    print(f"[{sched}] evaluated  {time.time() - T0:.0f}s")

RESULTS["by schedule"] = SUMMARY
RESULTS["runtime seconds"] = round(time.time() - T0, 1)
json.dump(dict(results=RESULTS, predictions_sha256=pred_hash, quick=QUICK), open(os.path.join(OUT, "results.json"), "w"), indent=1, default=str)

# %% [markdown]
# ## Printout

# %%
print("PREDICTIONS SHA-256:", pred_hash)
for sched, TAB in SUMMARY.items():
    print(f"\n==================== {sched.upper()} (training coverage target {SCHEDULES[sched]['coverage_target']}) ====================")
    for name, row in TAB.items():
        print("\n" + name)
        for k, v in row.items(): print(f"   {k:55s} {v}")
print("\nsaved to", OUT)
