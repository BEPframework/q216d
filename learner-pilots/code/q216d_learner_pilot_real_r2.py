# %% [markdown]
# # Q216D Learner Pilot R2: real learners, difficulty-aware base estimator
#
# R1 (real Riiid students): the Q216D commit layer on top of BKT cost +1.3 points of false mastery but cut certificate flips
# by 64% and revocations of skills students later proved by ~6x. But BKT was a weak base here (next-answer AUROC 0.589)
# because it ignores how hard each question is.
#
# R2 swaps in a difficulty-aware estimator (Elo-style knowledge tracing):
#   P(correct) = sigmoid(student ability + student-skill ability - question difficulty)
# - Question difficulties are estimated ONLY from students who are not in the test set, then frozen.
# - Skill mastery for certification = predicted P(correct) on a typical (median-difficulty) question of that skill.
# - Energy channel now uses RESPONSE TIME (unusually fast or slow answering vs the student's own history), not accuracy.
# - BKT (R1's fitted parameters) is kept as a reference base.
# Same outcome proxies, tuning rules and metrics as R1. Faster engine: each student only carries the skills they touched.
#
# Kaggle: CPU, Internet off, attach the Riiid competition data. Runtime: roughly 15-30 minutes.

# %%
import os, math, json, hashlib, time, glob
import numpy as np, pandas as pd
QUICK = os.environ.get("PILOT_QUICK", "0") == "1"
SMOKE = os.environ.get("RIIID_SMOKE", "0") == "1"
SEED = 2027                                            # different user sample from R1 (R1 used 2026)
N_USERS = 200 if QUICK else 4000
USER_MOD = 25
MIN_ANSWERS, MIN_SESSIONS, MAX_ANSWERS = 150, 5, 1500
SESSION_GAP_MS = 30 * 60 * 1000
FUTURE_N, FUTURE_OK = 4, 3
BAD_MIN_N, BAD_DROP = 6, 0.20
SLIP_LOW_ENERGY = 0.35
P_BKT = dict(init=0.3, learn=0.05, slip=0.2, guess=0.5, forget=0.005)   # fitted in R1, reused as the reference base
N_BOOT = 200 if QUICK else 2000
OUT = "/kaggle/working/learner_pilot_real_r2" if os.path.isdir("/kaggle/working") else "./learner_pilot_real_r2"
os.makedirs(OUT, exist_ok=True)
RESULTS = {}; T0 = time.time()
def log(msg): print(f"[{time.time() - T0:6.0f}s] {msg}", flush=True)
sig = lambda x: 1.0 / (1.0 + math.exp(-x))

# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)

# %%
PREDICTIONS = """
Q216D Learner Pilot R2 predictions (real Riiid learners, new user sample; written before the run)
Base = Elo-style tracing with question difficulty (difficulties from non-test students only).
Same proxies as R1: mastered = >=3 of next 4 answers on the skill correct; bad session = >=6 answers and accuracy
>=0.20 below the student's norm. All certifiers tuned on training students to one shared training coverage target.
P1 BASE: Elo next-answer AUROC on test students >= 0.70 and higher than BKT's.
P2 BETTER BASE: Elo-threshold false mastery is lower than BKT-threshold false mastery (point estimate).
P3 STABILITY KEPT: Hybrid(Elo) flips per student at most half of Elo-threshold's, and its revocations of later-proven
   skills after bad sessions at most half of Elo-threshold's (95% CI of the difference below 0).
P4 COST: Hybrid(Elo) false mastery minus Elo-threshold's is at most 0.02 (point estimate).
P5 VS HYSTERESIS: Hybrid(Elo) bad-session revocations are lower than Elo + hysteresis (95% CI below 0).
P6 RESPONSE-TIME ENERGY: Hybrid(Elo) + Energy has fewer bad-session revocations than Hybrid(Elo) (95% CI below 0).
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
    r = np.random.default_rng(1); os.makedirs(d, exist_ok=True)
    nq = 400; tags = r.integers(0, 30, nq); diff = r.normal(0, 1, nq)
    pd.DataFrame(dict(question_id=np.arange(nq), bundle_id=np.arange(nq), correct_answer=0, part=1,
                      tags=[f"{t} {t + 1}" for t in tags])).to_csv(os.path.join(d, "questions.csv"), index=False)
    rows = []
    for u in range(0, 25 * 600, 25):
        n = int(r.integers(100, 900)); t = 0; ab = r.normal()
        for i in range(n):
            t += int(r.choice([20000, 40000, 3 * 3600000, 26 * 3600000], p=[0.6, 0.3, 0.05, 0.05]))
            q = int(r.integers(nq)); ok = int(r.random() < 1 / (1 + math.exp(-(ab - diff[q] + 0.002 * i))))
            rows.append((t, u, q, 0, ok, float(r.lognormal(10, 0.5)) if i else np.nan))
            if r.random() < 0.02: rows.append((t, u, 5, 1, -1, np.nan))
    pd.DataFrame(rows, columns=["timestamp", "user_id", "content_id", "content_type_id", "answered_correctly",
                                "prior_question_elapsed_time"]).to_csv(os.path.join(d, "train.csv"), index=False)
    return d

DATA_DIR = find_dir()
if DATA_DIR is None:
    if SMOKE: DATA_DIR = make_smoke("/tmp/riiid_smoke2")
    else: raise SystemExit("Riiid data not found. In the right panel: Add Input -> Competitions -> 'Riiid Answer Correctness Prediction'.")

Qdf = pd.read_csv(os.path.join(DATA_DIR, "questions.csv"))
first_tag = Qdf["tags"].fillna("-1").astype(str).str.split().str[0].astype(int).values
TAG_IDS = {t: i for i, t in enumerate(sorted(set(first_tag)))}
Q_SKILL = np.array([TAG_IDS[t] for t in first_tag], np.int32); K = len(TAG_IDS); NQ = len(Q_SKILL)

parts = []
for ch in pd.read_csv(os.path.join(DATA_DIR, "train.csv"), chunksize=5_000_000,
                      usecols=["timestamp", "user_id", "content_id", "content_type_id", "answered_correctly", "prior_question_elapsed_time"],
                      dtype=dict(timestamp="int64", user_id="int32", content_id="int16", content_type_id="int8",
                                 answered_correctly="int8", prior_question_elapsed_time="float32")):
    ch = ch[(ch.content_type_id == 0) & (ch.user_id % USER_MOD == 0)]
    parts.append(ch.drop(columns="content_type_id"))
df = pd.concat(parts, ignore_index=True); del parts
df["order"] = np.arange(len(df)); df = df.sort_values(["user_id", "timestamp", "order"], kind="stable")
log(f"loaded {len(df):,} answers from {df.user_id.nunique():,} users; {K} skills, {NQ} questions")

def prep(g):
    g = g.iloc[:MAX_ANSWERS]
    ts = g.timestamp.values; y = g.answered_correctly.values.astype(np.int8); q = g.content_id.values.astype(np.int32)
    gsk = Q_SKILL[q]; used, sk = np.unique(gsk, return_inverse=True)          # local skill index per student
    new = np.r_[True, np.diff(ts) > SESSION_GAP_MS]; sess = np.cumsum(new) - 1; S = int(sess[-1]) + 1
    return dict(day=ts / 86_400_000.0, y=y, q=q, sk=sk.astype(np.int32), gsk=used, Kl=len(used), sess=sess, S=S,
                starts=np.r_[np.flatnonzero(new), len(ts)], el=g.prior_question_elapsed_time.values.astype(np.float64))

rng = np.random.default_rng(SEED)
uids = df.user_id.unique(); rng.shuffle(uids)
counts_per_user = df.groupby("user_id").size()
USERS, chosen = [], []
grouped = dict(tuple(df.groupby("user_id", sort=False)))
for uid in uids:
    if counts_per_user[uid] < MIN_ANSWERS: continue
    u = prep(grouped[uid])
    if u["S"] >= MIN_SESSIONS: USERS.append(u); chosen.append(uid)
    if len(USERS) >= N_USERS: break
TRAIN, TEST = USERS[: len(USERS) // 2], USERS[len(USERS) // 2:]
test_ids = set(chosen[len(USERS) // 2:])

# question difficulty from every loaded student who is NOT a test student
dq = df[~df.user_id.isin(test_ids)]
n_q = np.bincount(dq.content_id.values, minlength=NQ); c_q = np.bincount(dq.content_id.values, weights=dq.answered_correctly.values, minlength=NQ)
p_q = (c_q + 1) / (n_q + 2); B = -np.log(p_q / (1 - p_q))                    # difficulty on the logit scale
B_REF = np.array([np.median(B[Q_SKILL == k]) if (Q_SKILL == k).any() else 0.0 for k in range(K)])
RESULTS["questions with difficulty data (non-test students)"] = int((n_q > 0).sum())
del df, dq, grouped
RESULTS["users train / test"] = (len(TRAIN), len(TEST))
RESULTS["answers used"] = int(sum(len(u["y"]) for u in USERS))
RESULTS["sessions per user (median)"] = float(np.median([u["S"] for u in USERS]))
log(f"{len(TRAIN)} train / {len(TEST)} test users")

# %% [markdown]
# ## Outcome labels from later behavior (never seen by any model)

# %%
def add_labels(u):
    S, sk, y, sess = u["S"], u["sk"], u["y"], u["sess"]
    lab = np.full((S, u["Kl"]), -1, np.int8)
    for k in range(u["Kl"]):
        idx = np.flatnonzero(sk == k); sk_s = sess[idx]; cs = np.r_[0, np.cumsum(y[idx])]
        js = np.searchsorted(sk_s, np.arange(S), side="right"); ok = js + FUTURE_N <= len(idx)
        sums = np.where(ok, cs[np.minimum(js + FUTURE_N, len(idx))] - cs[js], 0)
        lab[ok, k] = (sums[ok] >= FUTURE_OK).astype(np.int8)
    n = np.diff(u["starts"]); acc = np.add.reduceat(y, u["starts"][:-1]) / n; uacc = y.mean()
    u["lab"] = lab; u["bad"] = (n >= BAD_MIN_N) & (acc <= uacc - BAD_DROP); u["normal"] = (n >= BAD_MIN_N) & ~u["bad"]
for u in USERS: add_labels(u)
RESULTS["share of sessions that are bad"] = round(float(np.mean(np.concatenate([u["bad"] for u in USERS]))), 4)
RESULTS["share of labeled skill-states that are mastered"] = round(float(np.mean(np.concatenate([u["lab"][u["lab"] >= 0] for u in USERS]))), 4)
log("labels done")

# %% [markdown]
# ## Base estimators
# Both record, at the end of each session, a mastery score per touched skill (skills not yet practiced are held at 0,
# so no model can certify a skill the student has never practiced).

# %%
def rt_energy(el, stats):
    """Response-time Energy: 0.75 normal; falls toward 0.3 when the student answers unusually fast or slow."""
    n, mu, m2 = stats
    if not np.isfinite(el) or el <= 0: return 0.75, stats
    x = math.log(el); e = 0.75
    if n >= 20:
        sd = math.sqrt(m2 / (n - 1)) or 1.0; z = abs(x - mu) / sd; e = 0.75 - 0.45 * min(1.0, max(0.0, z - 1.0))
    n += 1; d = x - mu; mu += d / n; m2 += d * (x - mu)
    return e, (n, mu, m2)

def elo_run(u, p, energy=False, record=True):
    k1, k2, lam, a = p["k_student"], p["k_skill"], p["decay"], p["anneal"]
    Kl = u["Kl"]; th_u = 0.0; th = [0.0] * Kl; cnt = [0] * Kl; lst = [-1.0] * Kl
    day, y, sk, q, st, el = u["day"], u["y"], u["sk"], u["q"], u["starts"], u["el"]; S = u["S"]
    bref = B_REF[u["gsk"]]; pcs = np.empty(len(y)); stats = (0, 0.0, 0.0)
    if record: M = np.zeros((S, Kl), np.float32); P = np.zeros((S, Kl), bool); L = np.full((S, Kl), -1e9, np.float32)
    for s in range(S):
        prac = set()
        for i in range(st[s], st[s + 1]):
            k = sk[i]; d = day[i]; t = th[k]
            if lam > 0 and lst[k] >= 0: t *= math.exp(-lam * (d - lst[k]))
            pr = sig(th_u + t - B[q[i]]); pcs[i] = pr
            e, stats = rt_energy(el[i], stats)
            err = y[i] - pr; sc = (e / 0.75) if (energy and not y[i]) else 1.0
            th_u += k1 * err * sc; th[k] = t + k2 / (1 + a * cnt[k]) * err * sc; cnt[k] += 1; lst[k] = d; prac.add(k)
        if record:
            dend = day[st[s + 1] - 1]; la = np.array(lst); tt = np.array(th)
            if lam > 0: tt = tt * np.exp(-lam * np.maximum(dend - la, 0))
            M[s] = np.where(la >= 0, 1 / (1 + np.exp(-(th_u + tt - bref))), 0.0); P[s, list(prac)] = True; L[s] = np.where(la >= 0, la, -1e9)
    return (pcs, M, P, L) if record else pcs

def bkt_run(u, p, record=True):
    f, sl, g, learn = p["forget"], p["slip"], p["guess"], p["learn"]
    Kl = u["Kl"]; mm = [p["init"]] * Kl; lst = [-1.0] * Kl; day, y, sk, st = u["day"], u["y"], u["sk"], u["starts"]; S = u["S"]
    pcs = np.empty(len(y))
    if record: M = np.zeros((S, Kl), np.float32); P = np.zeros((S, Kl), bool); L = np.full((S, Kl), -1e9, np.float32)
    for s in range(S):
        prac = set()
        for i in range(st[s], st[s + 1]):
            k = sk[i]; d = day[i]; m = mm[k]
            if f > 0 and lst[k] >= 0: m *= (1 - f) ** (d - lst[k])
            pcs[i] = m * (1 - sl) + (1 - m) * g
            post = m * (1 - sl) / (m * (1 - sl) + (1 - m) * g) if y[i] else m * sl / (m * sl + (1 - m) * (1 - g))
            mm[k] = post + (1 - post) * learn; lst[k] = d; prac.add(k)
        if record:
            dend = day[st[s + 1] - 1]; a = np.array(mm); la = np.array(lst)
            M[s] = np.where(la >= 0, a * (1 - f) ** np.maximum(dend - la, 0), 0.0); P[s, list(prac)] = True; L[s] = np.where(la >= 0, la, -1e9)
    return (pcs, M, P, L) if record else pcs

def auroc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, int)
    if len(y) == 0 or y.min() == y.max(): return float("nan")
    o = s.argsort(); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    _, inv, cnt = np.unique(s, return_inverse=True, return_counts=True)
    if (cnt > 1).any(): r = (np.bincount(inv, r) / cnt)[inv]
    P = y.sum(); N = len(y) - P
    return float((r[y == 1].sum() - P * (P + 1) / 2) / (P * N))

def cut(u, n=600):
    m = min(n, len(u["y"])); st = np.r_[u["starts"][u["starts"] < m], m]
    return dict(u, y=u["y"][:m], sk=u["sk"][:m], q=u["q"][:m], day=u["day"][:m], el=u["el"][:m], starts=st, S=len(st) - 1)
fit_set = [cut(u) for u in TRAIN[: (20 if QUICK else 300)]]
def loglik(p):
    ll = 0.0
    for u in fit_set:
        pc = np.clip(elo_run(u, p, record=False), 1e-4, 1 - 1e-4); ll += float(np.sum(np.where(u["y"] == 1, np.log(pc), np.log(1 - pc))))
    return ll
EGRID = [dict(k_student=a, k_skill=b, decay=c, anneal=d) for a in (0.02, 0.05, 0.1) for b in (0.1, 0.2, 0.4)
         for c in (0.0, 0.01, 0.03) for d in (0.0, 0.05)]
if QUICK: EGRID = EGRID[::7]
P_ELO = max(EGRID, key=loglik)
RESULTS["fitted Elo"] = P_ELO
RESULTS["Elo parameters at a grid edge"] = [k for k, v in dict(k_student=(0.02, 0.1), k_skill=(0.1, 0.4), decay=(0.0, 0.03), anneal=(0.0, 0.05)).items() if P_ELO[k] in v]
log(f"fitted Elo {P_ELO}")

for name, fn in (("elo", lambda u: elo_run(u, P_ELO)), ("elo_energy", lambda u: elo_run(u, P_ELO, energy=True)), ("bkt", lambda u: bkt_run(u, P_BKT))):
    for u in USERS:
        pcs, M, P, L = fn(u); u[name] = (M, P, L); u[name + "_pc"] = pcs
    RESULTS[f"next-answer AUROC, {name} (test)"] = round(auroc(np.concatenate([u[name + '_pc'] for u in TEST]), np.concatenate([u['y'] for u in TEST])), 4)
    log(f"{name} traces done")

# %% [markdown]
# ## Certifiers, metrics, tuning (training students only)

# %%
def cert_thr(u, thr, tr): return u[tr][0] >= thr

def cert_hyst(u, grant, revoke, tr):
    M = u[tr][0]; c = np.zeros(M.shape[1], bool); out = np.empty(M.shape, bool)
    for s in range(len(M)):
        c = np.where(~c & (M[s] >= grant), True, np.where(c & (M[s] < revoke), False, c)); out[s] = c
    return out

THETA, PHI, PHI_LOW, FLOOR = 0.22, 0.58, 0.16, 0.05
def cert_hybrid(u, up, down, expire, tr):
    M, P, L = u[tr]; Kl = M.shape[1]; day_end = u["day"][u["starts"][1:] - 1]
    c = np.zeros(Kl, bool); vec = np.zeros(Kl); app = np.zeros(Kl); out = np.empty(M.shape, bool)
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
        for s in np.flatnonzero(u[kind]):
            if s < 1: continue
            keep = cert[s - 1] & (lab[s] == 1); wn += int(keep.sum()); wl += int((keep & ~cert[s]).sum())
        r[kind + "_l"], r[kind + "_n"] = wl, wn
    return r

def table(users, fn):
    rows = [counts(u, fn(u)) for u in users]
    return {k: np.array([r[k] for r in rows]) for k in rows[0]}
fm = lambda c: c["cw"].sum() / max(1, c["cn"].sum())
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

TARGET = round(float(cov(table(TRAIN, lambda u: cert_thr(u, 0.80, "elo")))), 4)
RESULTS["shared training coverage target (Elo at 0.80)"] = TARGET
def tune(fn_of_cfg, cfgs):
    scored = []
    for cfg in cfgs:
        c = table(TRAIN, lambda u: fn_of_cfg(u, cfg)); scored.append((cfg, float(fm(c)), float(cov(c))))
    ok = [x for x in scored if x[2] >= TARGET]
    b = min(ok, key=lambda x: x[1]) if ok else max(scored, key=lambda x: x[2])
    return b[0], dict(train_false_mastery=round(b[1], 4), train_coverage=round(b[2], 4), reached_target=bool(ok))

THRS = [round(x, 3) for x in np.arange(0.3, 0.99, 0.025)]
HYST = [(g, round(g - d, 2)) for g in (0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95) for d in (0.1, 0.2, 0.3)]
HYB = [(a, b, x) for a in (0.6, 0.9, 1.2, 1.5, 2.0) for b in (0.3, 0.6, 0.9) for x in (None, 14, 30)]
if QUICK: THRS, HYST, HYB = THRS[::4], HYST[::5], HYB[::6]
te_, ie_ = tune(lambda u, t: cert_thr(u, t, "elo"), THRS)
tb_, ib_ = tune(lambda u, t: cert_thr(u, t, "bkt"), THRS)
th_, ih_ = tune(lambda u, c: cert_hyst(u, *c, "elo"), HYST); log("thresholds and hysteresis tuned")
ty_, iy_ = tune(lambda u, c: cert_hybrid(u, *c, "elo"), HYB)
tz_, iz_ = tune(lambda u, c: cert_hybrid(u, *c, "bkt"), HYB); log("hybrids tuned")
MODELS = {
    "BKT threshold (reference)": (lambda u: cert_thr(u, tb_, "bkt"), dict(threshold=tb_, **ib_)),
    "Hybrid on BKT (reference)": (lambda u: cert_hybrid(u, *tz_, "bkt"), dict(tau_up=tz_[0], tau_down=tz_[1], expire_days=tz_[2], **iz_)),
    "Elo threshold": (lambda u: cert_thr(u, te_, "elo"), dict(threshold=te_, **ie_)),
    "Elo + hysteresis": (lambda u: cert_hyst(u, *th_, "elo"), dict(grant=th_[0], revoke=th_[1], **ih_)),
    "Hybrid(Elo)": (lambda u: cert_hybrid(u, *ty_, "elo"), dict(tau_up=ty_[0], tau_down=ty_[1], expire_days=ty_[2], **iy_)),
    "Hybrid(Elo) + response-time Energy (same settings)": (lambda u: cert_hybrid(u, *ty_, "elo_energy"), {}),
    "Elo threshold + response-time Energy (same threshold)": (lambda u: cert_thr(u, te_, "elo_energy"), {})}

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
                 "revoked a later-proven skill after BAD session": round(float(wbad(c)), 4),
                 "revoked a later-proven skill after NORMAL session": round(float(wnorm(c)), 4)}
H, E, Y, HE, Bt = C["Hybrid(Elo)"], C["Elo threshold"], C["Elo + hysteresis"], C["Hybrid(Elo) + response-time Energy (same settings)"], C["BKT threshold (reference)"]
TAB["COMPARISONS (point estimate, 95% bootstrap CI over test students)"] = {
    "false mastery: Elo threshold - BKT threshold": boot(E, Bt, fm),
    "false mastery: Hybrid(Elo) - Elo threshold": boot(H, E, fm),
    "false mastery: Elo hysteresis - Hybrid(Elo)": boot(Y, H, fm),
    "coverage: Hybrid(Elo) - Elo threshold": boot(H, E, cov),
    "flips: Hybrid(Elo) - Elo threshold": boot(H, E, flips),
    "flips ratio Hybrid(Elo) / Elo threshold": round(float(flips(H) / max(1e-9, flips(E))), 3),
    "bad-session revocations: Hybrid(Elo) - Elo threshold": boot(H, E, wbad),
    "bad-session revocations ratio Hybrid(Elo) / Elo threshold": round(float(wbad(H) / max(1e-9, wbad(E))), 3),
    "bad-session revocations: Hybrid(Elo) - Elo hysteresis": boot(H, Y, wbad),
    "bad-session revocations: Hybrid(Elo)+Energy - Hybrid(Elo)": boot(HE, H, wbad),
    "normal-session revocations: Hybrid(Elo) - Elo threshold": boot(H, E, wnorm)}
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
