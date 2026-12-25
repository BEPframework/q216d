# %% [markdown]
# # Q216D Learner Pilot R1: real learners (Riiid / EdNet data)
#
# Simulated v4 result: with regular practice, the Q216D commit layer on top of BKT gave ~1 point more false mastery than
# BKT, but 29% fewer certificate flips and ~5x fewer wrongful losses of mastery after low-Energy sessions.
# R1 asks whether that holds on REAL students.
#
# Data: Kaggle competition "Riiid Answer Correctness Prediction" (TOEIC English test prep, ~100M answers).
# Real data has no "true mastery", so outcomes are judged by what the student did LATER:
# - Skill = the question's first tag.
# - Session = answers with no gap longer than 30 minutes.
# - "Truly mastered" at the end of a session = at least 3 of the next 4 answers on that skill (in later sessions) correct;
#   "not mastered" = 2 or fewer. Skills without 4 later answers are left out of accuracy metrics.
# - "Bad session" (for the metric) = at least 6 answers and session accuracy at least 0.20 below the student's overall accuracy.
# - Energy channel (online, used by the "+ Energy" models): accuracy so far in this session vs the student's accuracy
#   before this session. This is a weak, partly circular stand-in for real Energy.
#
# Every certifier is tuned on TRAINING students only, to the same training coverage (the coverage BKT reaches at a 0.80
# threshold on training students). Test students are used once. 95% bootstrap CIs over test students.
#
# Kaggle: CPU is fine, Internet off, attach the Riiid competition data. Runtime: roughly 15-30 minutes.

# %%
import os, math, json, hashlib, time, glob
import numpy as np, pandas as pd
QUICK = os.environ.get("PILOT_QUICK", "0") == "1"
SMOKE = os.environ.get("RIIID_SMOKE", "0") == "1"      # synthetic Riiid-format data, only for testing the code
SEED = 2026
N_USERS = 200 if QUICK else 4000                        # half train, half test
USER_MOD = 25                                           # read users with user_id % 25 == 0 (~16k users) to save time
MIN_ANSWERS, MIN_SESSIONS, MAX_ANSWERS = 150, 5, 1500
SESSION_GAP_MS = 30 * 60 * 1000
FUTURE_N, FUTURE_OK = 4, 3
BAD_MIN_N, BAD_DROP = 6, 0.20
SLIP_LOW_ENERGY = 0.35
N_BOOT = 200 if QUICK else 2000
OUT = "/kaggle/working/learner_pilot_real_r1" if os.path.isdir("/kaggle/working") else "./learner_pilot_real_r1"
os.makedirs(OUT, exist_ok=True)
RESULTS = {}; T0 = time.time()
def log(msg): print(f"[{time.time() - T0:6.0f}s] {msg}", flush=True)

# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)
# "Hybrid" = tuned BKT + Q216D commit layer without the Energy channel.

# %%
PREDICTIONS = """
Q216D Learner Pilot R1 predictions (real Riiid learners; written before the run)
Basis: simulated v4 (weekly practice). Proxies: mastery = >=3 of next 4 answers on the skill correct;
bad session = >=6 answers and accuracy >=0.20 below the student's overall accuracy.
All certifiers tuned on training students to the same training coverage.
R1 BAD DAYS: hybrid de-certifies later-confirmed skills after bad sessions at most half as often as BKT
   (point estimate), and the 95% CI of the difference is below 0.
R2 STABILITY: hybrid flips per student are lower than BKT's (95% CI below 0).
R3 COST: hybrid false mastery is higher than BKT's by at most 0.02 (point estimate <= 0.02).
R4 VS HYSTERESIS: hybrid de-certifies after bad sessions less often than hysteresis (95% CI below 0).
R5 SPECIFICITY: hybrid's reduction in de-certification of later-confirmed skills is larger after bad sessions than after
   normal sessions (ratio hybrid/BKT lower for bad sessions).
R6 ENERGY: hybrid + Energy de-certifies after bad sessions less often than hybrid (point estimate).
"""
pred_hash = hashlib.sha256(PREDICTIONS.encode()).hexdigest()
open(os.path.join(OUT, "predictions.txt"), "w").write(PREDICTIONS)
print("PREDICTIONS SHA-256:", pred_hash, "\n(email this to yourself now)")

# %% [markdown]
# ## Load data

# %%
def find_dir():
    for f in glob.glob("/kaggle/input/**/train.csv", recursive=True):
        d = os.path.dirname(f)
        if os.path.exists(os.path.join(d, "questions.csv")): return d
    return None

def make_smoke(d):
    """Synthetic data in Riiid's format, only for checking that the code runs."""
    r = np.random.default_rng(1); os.makedirs(d, exist_ok=True)
    nq = 400; tags = r.integers(0, 30, nq)
    pd.DataFrame(dict(question_id=np.arange(nq), bundle_id=np.arange(nq), correct_answer=0, part=1,
                      tags=[f"{t} {t + 1}" for t in tags])).to_csv(os.path.join(d, "questions.csv"), index=False)
    rows = []
    for u in range(0, 25 * 600, 25):
        n = int(r.integers(100, 900)); t = 0; ab = r.normal()
        for i in range(n):
            t += int(r.choice([20000, 40000, 3 * 3600000, 26 * 3600000], p=[0.6, 0.3, 0.05, 0.05]))
            q = int(r.integers(nq)); ok = int(r.random() < 1 / (1 + math.exp(-(ab + 0.002 * i))))
            rows.append((t, u, q, 0, ok, 20000.0))
            if r.random() < 0.02: rows.append((t, u, 5, 1, -1, np.nan))
    pd.DataFrame(rows, columns=["timestamp", "user_id", "content_id", "content_type_id", "answered_correctly",
                                "prior_question_elapsed_time"]).to_csv(os.path.join(d, "train.csv"), index=False)
    return d

DATA_DIR = find_dir()
if DATA_DIR is None:
    if SMOKE: DATA_DIR = make_smoke("/tmp/riiid_smoke")
    else: raise SystemExit("Riiid data not found. In the right panel: Add Input -> Competitions -> 'Riiid Answer Correctness Prediction'.")

Q = pd.read_csv(os.path.join(DATA_DIR, "questions.csv"))
first_tag = Q["tags"].fillna("-1").astype(str).str.split().str[0].astype(int).values
TAG_IDS = {t: i for i, t in enumerate(sorted(set(first_tag)))}
Q_SKILL = np.array([TAG_IDS[t] for t in first_tag], np.int32); K = len(TAG_IDS)

parts = []
for ch in pd.read_csv(os.path.join(DATA_DIR, "train.csv"), chunksize=5_000_000,
                      usecols=["timestamp", "user_id", "content_id", "content_type_id", "answered_correctly"],
                      dtype=dict(timestamp="int64", user_id="int32", content_id="int16", content_type_id="int8", answered_correctly="int8")):
    ch = ch[(ch.content_type_id == 0) & (ch.user_id % USER_MOD == 0)]
    parts.append(ch[["timestamp", "user_id", "content_id", "answered_correctly"]])
df = pd.concat(parts, ignore_index=True); del parts
df["order"] = np.arange(len(df)); df = df.sort_values(["user_id", "timestamp", "order"], kind="stable")
log(f"loaded {len(df):,} answers from {df.user_id.nunique():,} users; {K} skills")

def prep(g):
    g = g.iloc[:MAX_ANSWERS]
    ts = g.timestamp.values; y = g.answered_correctly.values.astype(np.int8); sk = Q_SKILL[g.content_id.values]
    new = np.r_[True, np.diff(ts) > SESSION_GAP_MS]; sess = np.cumsum(new) - 1; S = int(sess[-1]) + 1
    starts = np.r_[np.flatnonzero(new), len(ts)]
    return dict(day=ts / 86_400_000.0, y=y, sk=sk, sess=sess, S=S, starts=starts)

USERS = []
rng = np.random.default_rng(SEED)
groups = list(df.groupby("user_id", sort=True)); rng.shuffle(groups)
for uid, g in groups:
    if len(g) < MIN_ANSWERS: continue
    u = prep(g)
    if u["S"] >= MIN_SESSIONS: USERS.append(u)
    if len(USERS) >= N_USERS: break
del df, groups
TRAIN, TEST = USERS[: len(USERS) // 2], USERS[len(USERS) // 2:]
RESULTS["users train / test"] = (len(TRAIN), len(TEST))
RESULTS["answers used"] = int(sum(len(u["y"]) for u in USERS))
RESULTS["sessions per user (median)"] = float(np.median([u["S"] for u in USERS]))
log(f"{len(TRAIN)} train / {len(TEST)} test users")

# %% [markdown]
# ## Outcome labels from later behavior (never seen by any model)

# %%
def add_labels(u):
    S, sk, y, sess = u["S"], u["sk"], u["y"], u["sess"]
    lab = np.full((S, K), -1, np.int8)
    for k in np.unique(sk):
        idx = np.flatnonzero(sk == k); sk_s = sess[idx]; cs = np.r_[0, np.cumsum(y[idx])]
        js = np.searchsorted(sk_s, np.arange(S), side="right"); ok = js + FUTURE_N <= len(idx)
        sums = np.where(ok, cs[np.minimum(js + FUTURE_N, len(idx))] - cs[js], 0)
        lab[ok, k] = (sums[ok] >= FUTURE_OK).astype(np.int8)
    n = np.diff(u["starts"]); acc = np.add.reduceat(y, u["starts"][:-1]) / n; uacc = y.mean()
    u["lab"] = lab
    u["bad"] = (n >= BAD_MIN_N) & (acc <= uacc - BAD_DROP)
    u["normal"] = (n >= BAD_MIN_N) & ~u["bad"]
for u in USERS: add_labels(u)
RESULTS["share of sessions that are bad"] = round(float(np.mean(np.concatenate([u["bad"] for u in USERS]))), 4)
RESULTS["share of labeled skill-states that are mastered"] = round(float(np.mean(np.concatenate([u["lab"][u["lab"] >= 0] for u in USERS]))), 4)
log("labels done")

# %% [markdown]
# ## BKT + forgetting (fast scalar loop), fitted on training students

# %%
def bkt_run(u, p, energy=False, record=True):
    f, sl0, g, learn = p["forget"], p["slip"], p["guess"], p["learn"]
    mm = [p["init"]] * K; lst = [-1.0] * K; day, y, sk, st = u["day"], u["y"], u["sk"], u["starts"]; S = u["S"]
    pcs = np.empty(len(y)); tot_n = tot_c = 0
    if record:
        M = np.empty((S, K), np.float32); P = np.zeros((S, K), bool); L = np.empty((S, K), np.float32)
    for s in range(S):
        sn = sc = 0; prac = set()
        for i in range(st[s], st[s + 1]):
            k = sk[i]; d = day[i]; m = mm[k]; l = lst[k]
            if f > 0 and l >= 0: m *= (1 - f) ** (d - l)
            pcs[i] = m * (1 - sl0) + (1 - m) * g
            ok = y[i]; sl = sl0
            if energy and not ok and tot_n >= 20 and sn >= 3:
                dip = tot_c / tot_n - sc / sn
                e = min(1.0, max(0.0, 0.75 - 1.5 * max(0.0, dip)))
                sl = sl0 + (SLIP_LOW_ENERGY - sl0) * min(1.0, max(0.0, 1 - e / 0.75))
            post = m * (1 - sl) / (m * (1 - sl) + (1 - m) * g) if ok else m * sl / (m * sl + (1 - m) * (1 - g))
            mm[k] = post + (1 - post) * learn; lst[k] = d; sn += 1; sc += ok; prac.add(k)
        tot_n += sn; tot_c += sc
        if record:
            dend = day[st[s + 1] - 1]; a = np.array(mm); la = np.array(lst)
            M[s] = a * np.where(la >= 0, (1 - f) ** np.maximum(dend - la, 0), 1.0); P[s, list(prac)] = True
            L[s] = np.where(la >= 0, la, -1e9)
    return (pcs, M, P, L) if record else pcs

def loglik(p, users):
    ll = 0.0
    for u in users:
        pc = np.clip(bkt_run(u, p, record=False), 1e-4, 1 - 1e-4); ll += float(np.sum(np.where(u["y"] == 1, np.log(pc), np.log(1 - pc))))
    return ll
fit_set = [dict(u, y=u["y"][:600], sk=u["sk"][:600], day=u["day"][:600],
                starts=np.r_[u["starts"][u["starts"] < 600], min(600, len(u["y"]))]) for u in TRAIN[: (20 if QUICK else 300)]]
for u in fit_set: u["S"] = len(u["starts"]) - 1
GRID = [dict(init=i, learn=l, slip=sl, guess=g, forget=0.0) for i in (0.1, 0.3, 0.5) for l in (0.02, 0.05, 0.1, 0.2)
        for sl in (0.05, 0.1, 0.2, 0.3) for g in (0.2, 0.35, 0.5)]
if QUICK: GRID = GRID[::9]
best = max(GRID, key=lambda p: loglik(p, fit_set))
P_F = max([dict(best, forget=f) for f in (0.0, 0.005, 0.01, 0.02, 0.05, 0.1)], key=lambda p: loglik(p, fit_set))
RESULTS["fitted BKT + forgetting"] = P_F
RESULTS["fitted parameters at a grid edge"] = [k for k, v in dict(init=(0.1, 0.5), learn=(0.02, 0.2), slip=(0.05, 0.3), guess=(0.2, 0.5), forget=(0.0, 0.1)).items() if P_F[k] in v]
log(f"fitted {P_F}")

def auroc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, int)
    if len(y) == 0 or y.min() == y.max(): return float("nan")
    o = s.argsort(); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    for v in np.unique(s): i = s == v; r[i] = r[i].mean()
    P = y.sum(); N = len(y) - P
    return float((r[y == 1].sum() - P * (P + 1) / 2) / (P * N))

TRACE = {}
for name, en in (("plain", False), ("energy", True)):
    for u in USERS:
        pcs, M, P, L = bkt_run(u, P_F, energy=en); u[name] = (M, P, L); u[name + "_pc"] = pcs
    RESULTS[f"next-answer AUROC, BKT {name} (test)"] = round(auroc(np.concatenate([u[name + '_pc'] for u in TEST]), np.concatenate([u['y'] for u in TEST])), 4)
    log(f"BKT {name} traces done")

# %% [markdown]
# ## Certifiers (computed from the BKT traces), metrics, tuning

# %%
def cert_bkt(u, thr, tr="plain"): return u[tr][0] >= thr

def cert_hyst(u, grant, revoke, tr="plain"):
    M = u[tr][0]; c = np.zeros(K, bool); out = np.empty(M.shape, bool)
    for s in range(len(M)):
        c = np.where(~c & (M[s] >= grant), True, np.where(c & (M[s] < revoke), False, c)); out[s] = c
    return out

THETA, PHI, PHI_LOW, FLOOR = 0.22, 0.58, 0.16, 0.05
def cert_hybrid(u, up, down, expire, tr="plain"):
    M, P, L = u[tr]; day_end = u["day"][u["starts"][1:] - 1]
    c = np.zeros(K, bool); vec = np.zeros(K); app = np.zeros(K); out = np.empty(M.shape, bool)
    for s in range(len(M)):
        pr = P[s]; evid = 2 * (M[s] - 0.5); sup = np.where(c, -evid, evid); hi = sup > THETA
        vec = np.where(pr & hi, np.maximum(vec, sup), np.where(pr & ~hi, vec * (1 - PHI), vec))
        app = np.where(pr, (1 - PHI_LOW) * app + vec, app)
        fl = pr & (app > np.where(c, down, up))
        c = c ^ fl; app[fl] = 0.0; vec[fl] = 0.0
        vec[pr & ~fl & (vec < FLOOR)] = 0.0
        out[s] = c if expire is None else c & (day_end[s] - L[s] <= expire)
    return out

def counts(u, cert):
    lab = u["lab"]; known = lab >= 0
    r = dict(cw=int((cert & (lab == 0)).sum()), cn=int((cert & known).sum()), ct=int((cert & (lab == 1)).sum()), tn=int((lab == 1).sum()),
             flips=int((cert[1:] != cert[:-1]).sum()))
    for kind in ("bad", "normal"):
        wl = wn = 0
        for s in np.flatnonzero(u[kind])[np.flatnonzero(u[kind]) >= 1]:
            keep = cert[s - 1] & (lab[s] == 1); wn += int(keep.sum()); wl += int((keep & ~cert[s]).sum())
        r[kind + "_l"], r[kind + "_n"] = wl, wn
    return r

def table(users, fn):
    rows = [counts(u, fn(u)) for u in users]
    return {k: np.array([r[k] for r in rows]) for k in rows[0]}
fm  = lambda c: c["cw"].sum() / max(1, c["cn"].sum())
cov = lambda c: c["ct"].sum() / max(1, c["tn"].sum())
wbad = lambda c: c["bad_l"].sum() / max(1, c["bad_n"].sum())
wnorm = lambda c: c["normal_l"].sum() / max(1, c["normal_n"].sum())
flips = lambda c: c["flips"].mean()

BR = np.random.default_rng(SEED + 7)
def boot(ca, cb, f):
    n = len(ca["cw"]); d = []
    for _ in range(N_BOOT):
        i = BR.integers(0, n, n); d.append(f({k: v[i] for k, v in ca.items()}) - f({k: v[i] for k, v in cb.items()}))
    return round(float(f(ca) - f(cb)), 4), [round(float(np.quantile(d, 0.025)), 4), round(float(np.quantile(d, 0.975)), 4)]

TARGET = round(float(cov(table(TRAIN, lambda u: cert_bkt(u, 0.80)))), 4)
RESULTS["training coverage target (BKT at 0.80)"] = TARGET
def tune(fn_of_cfg, cfgs):
    scored = []
    for cfg in cfgs:
        c = table(TRAIN, lambda u: fn_of_cfg(u, cfg)); scored.append((cfg, fm(c), cov(c)))
    ok = [x for x in scored if x[2] >= TARGET]
    b = min(ok, key=lambda x: x[1]) if ok else max(scored, key=lambda x: x[2])
    return b[0], dict(train_false_mastery=round(b[1], 4), train_coverage=round(b[2], 4), reached_target=bool(ok))

THRS = [round(x, 3) for x in np.arange(0.3, 0.99, 0.025)]
HYST = [(g, round(g - d, 2)) for g in (0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95) for d in (0.1, 0.2, 0.3)]
HYB = [(a, b, x) for a in (0.6, 0.9, 1.2, 1.5, 2.0) for b in (0.3, 0.6, 0.9) for x in (None, 14, 30)]
if QUICK: THRS, HYST, HYB = THRS[::4], HYST[::5], HYB[::6]
t_b, i_b = tune(lambda u, t: cert_bkt(u, t), THRS); log("BKT tuned")
t_h, i_h = tune(lambda u, c: cert_hyst(u, *c), HYST); log("hysteresis tuned")
t_y, i_y = tune(lambda u, c: cert_hybrid(u, *c), HYB); log("hybrid tuned")
MODELS = {
    "BKT + forgetting": (lambda u: cert_bkt(u, t_b), dict(threshold=t_b, **i_b)),
    "BKT + forgetting + Energy (same threshold)": (lambda u: cert_bkt(u, t_b, "energy"), {}),
    "BKT + hysteresis": (lambda u: cert_hyst(u, *t_h), dict(grant=t_h[0], revoke=t_h[1], **i_h)),
    "Hybrid": (lambda u: cert_hybrid(u, *t_y), dict(tau_up=t_y[0], tau_down=t_y[1], expire_days=t_y[2], **i_y)),
    "Hybrid + Energy (same settings)": (lambda u: cert_hybrid(u, *t_y, tr="energy"), {})}

# %% [markdown]
# ## Evaluate once on test students

# %%
C, TAB = {}, {}
for name, (fn, info) in MODELS.items():
    c = table(TEST, fn); C[name] = c
    TAB[name] = {"tuned on training students": info,
                 "false mastery (certified, then failed later)": round(float(fm(c)), 4),
                 "coverage of later-confirmed skills": round(float(cov(c)), 4),
                 "certificate flips per student": round(float(flips(c)), 2),
                 "de-certification of later-confirmed skills after BAD sessions": round(float(wbad(c)), 4),
                 "de-certification of later-confirmed skills after NORMAL sessions": round(float(wnorm(c)), 4)}
H, B, Y, HE = C["Hybrid"], C["BKT + forgetting"], C["BKT + hysteresis"], C["Hybrid + Energy (same settings)"]
TAB["COMPARISONS (point estimate, 95% bootstrap CI over test students)"] = {
    "false mastery: Hybrid - BKT": boot(H, B, fm),
    "false mastery: Hysteresis - Hybrid": boot(Y, H, fm),
    "coverage: Hybrid - BKT": boot(H, B, cov),
    "flips: Hybrid - BKT": boot(H, B, flips),
    "flips: Hybrid - Hysteresis": boot(H, Y, flips),
    "bad-session de-cert: Hybrid - BKT": boot(H, B, wbad),
    "bad-session de-cert: Hybrid - Hysteresis": boot(H, Y, wbad),
    "bad-session de-cert: Hybrid+Energy - Hybrid": boot(HE, H, wbad),
    "normal-session de-cert: Hybrid - BKT": boot(H, B, wnorm),
    "ratio Hybrid/BKT, bad sessions": round(float(wbad(H) / max(1e-9, wbad(B))), 3),
    "ratio Hybrid/BKT, normal sessions": round(float(wnorm(H) / max(1e-9, wnorm(B))), 3)}
RESULTS["test"] = TAB
RESULTS["runtime seconds"] = round(time.time() - T0, 1)
json.dump(dict(results=RESULTS, predictions_sha256=pred_hash, quick=QUICK, smoke=SMOKE), open(os.path.join(OUT, "results.json"), "w"), indent=1, default=str)

print("PREDICTIONS SHA-256:", pred_hash)
for k, v in RESULTS.items():
    if k != "test": print(f"{k}: {v}")
for name, row in TAB.items():
    print("\n" + name)
    for k, v in row.items(): print(f"   {k:62s} {v}")
print("\nsaved to", OUT)
