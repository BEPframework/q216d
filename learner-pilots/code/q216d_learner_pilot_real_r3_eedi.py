# %% [markdown]
# # Q216D Learner Pilot R3: student self-confidence as an untrusted channel (Eedi math data)
#
# R1-R2 (real Riiid students) showed that smoothing certificates is very valuable, but on a strong estimator simple
# two-threshold hysteresis did it as well as the Q216D commit rule. The part of Q216D that hysteresis does NOT have is
# provenance gating: a self-report can add pressure but can never commit a record on its own.
#
# R3 tests that on real school students: Eedi (NeurIPS 2020 Education Challenge) math answers, where students often rate
# their confidence (0 = guess, 100 = sure). High confidence (>= 75) is treated as the student saying "I know this".
# Compared, all on the same difficulty-aware Elo estimator and tuned on training students to one coverage target:
#   1. Hysteresis ignoring confidence            (baseline to beat)
#   2. Hysteresis, credulous confidence          (high confidence pushes the estimate to 95%)
#   3. Hysteresis, confidence as weak evidence   (standard Bayesian: odds x1.5)
#   4. Q216D hybrid ignoring confidence
#   5. Q216D hybrid + confidence as an untrusted channel (weight 0.25, can never commit alone)
# Outcome proxies as in R1-R2: "mastered" = >= 3 of the next 4 answers on that skill correct.
# "Overconfident" = the student gave high confidence on that skill within the last 14 days.
#
# Data: the notebook looks for the Eedi files in attached inputs first; if none, it downloads them from the Hugging Face
# mirror "Lucy9999/NIPS34" (Kaggle setting Internet ON is then required). CPU is fine. Runtime: roughly 20-40 minutes.

# %%
import os, math, json, hashlib, time, glob, ast
import numpy as np, pandas as pd
QUICK = os.environ.get("PILOT_QUICK", "0") == "1"
SMOKE = os.environ.get("EEDI_SMOKE", "0") == "1"
SEED = 2028
HF_REPO = "Lucy9999/NIPS34"
N_USERS = 200 if QUICK else 4000
N_CAND = 600 if QUICK else 9000
MIN_ANSWERS, MIN_SESSIONS, MIN_CONF, MAX_ANSWERS = 150, 5, 20, 1500
SESSION_GAP_S = 30 * 60
CONF_HIGH = 75
CLAIM_WINDOW_DAYS = 14
FUTURE_N, FUTURE_OK = 4, 3
BAD_MIN_N, BAD_DROP = 6, 0.20
N_BOOT = 200 if QUICK else 2000
OUT = "/kaggle/working/learner_pilot_real_r3" if os.path.isdir("/kaggle/working") else "./learner_pilot_real_r3"
os.makedirs(OUT, exist_ok=True)
RESULTS = {}; T0 = time.time()
def log(msg): print(f"[{time.time() - T0:6.0f}s] {msg}", flush=True)
sig = lambda x: 1.0 / (1.0 + math.exp(-x))

# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)

# %%
PREDICTIONS = """
Q216D Learner Pilot R3 predictions (real Eedi school students; written before the run)
High confidence = rating >= 75. Overconfident state = high confidence on the skill within 14 days, and the student then
fails (fewer than 3 of the next 4 answers on that skill correct). All certifiers on the same Elo estimator, tuned on
training students to one shared training coverage target. 95% bootstrap CIs over test students.
C0 SANITY: high-confidence answers are correct at least 10 points more often than other rated answers.
C1 CREDULITY HARMS: credulous hysteresis certifies overconfident states at >= 1.5x the rate of baseline hysteresis.
C2 PROVENANCE IS SAFE: hybrid + confidence certifies overconfident states at most 0.02 more often than baseline hysteresis.
C3 Q216D USES CONFIDENCE BETTER THAN BAYES: hybrid + confidence certifies overconfident states less often than
   weak-evidence hysteresis (point estimate).
C4 CONFIDENCE ADDS VALUE INSIDE Q216D: hybrid + confidence has lower false mastery than hybrid ignoring confidence
   (point estimate).
C5 DISTINCT ADVANTAGE OVER HYSTERESIS: hybrid + confidence false mastery lower than baseline hysteresis (95% CI below 0).
   (Author's expectation before the run: likely fails, given R2.)
"""
pred_hash = hashlib.sha256(PREDICTIONS.encode()).hexdigest()
open(os.path.join(OUT, "predictions.txt"), "w").write(PREDICTIONS)
print("PREDICTIONS SHA-256:", pred_hash, "\n(email this to yourself now)")

# %% [markdown]
# ## Get the data

# %%
NEED = ["train_task_1_2.csv", "answer_metadata_task_1_2.csv", "question_metadata_task_1_2.csv", "subject_metadata.csv"]

def make_smoke(d):
    r = np.random.default_rng(1); os.makedirs(d, exist_ok=True)
    pd.DataFrame(dict(SubjectId=range(40), Name="s", ParentId=0, Level=[0] + [1] * 3 + [2] * 6 + [3] * 30)).to_csv(os.path.join(d, NEED[3]), index=False)
    nq = 500; subj = r.integers(10, 40, nq); diff = r.normal(0, 1, nq)
    pd.DataFrame(dict(QuestionId=range(nq), SubjectId=[str([0, 1, 4, int(s)]) for s in subj])).to_csv(os.path.join(d, NEED[2]), index=False)
    rows, meta = [], []; aid = 0
    for u in range(1500):
        n = int(r.integers(60, 700)); t = pd.Timestamp("2019-09-01") ; ab = r.normal(); over = r.random() < 0.3
        for i in range(n):
            t += pd.Timedelta(seconds=int(r.choice([30, 60, 4 * 3600, 30 * 3600], p=[0.6, 0.3, 0.05, 0.05])))
            q = int(r.integers(nq)); p = 1 / (1 + math.exp(-(ab - diff[q] + 0.002 * i))); ok = int(r.random() < p)
            conf = (min(100, int(100 * p + 25 * over + r.normal(0, 15))) if r.random() < 0.5 else np.nan)
            rows.append((q, u, aid, ok, 1, 1)); meta.append((aid, t.strftime("%Y-%m-%d %H:%M:%S.000"), conf, 0, 0, 0)); aid += 1
    pd.DataFrame(rows, columns=["QuestionId", "UserId", "AnswerId", "IsCorrect", "CorrectAnswer", "AnswerValue"]).to_csv(os.path.join(d, NEED[0]), index=False)
    pd.DataFrame(meta, columns=["AnswerId", "DateAnswered", "Confidence", "GroupId", "QuizId", "SchemeOfWorkId"]).to_csv(os.path.join(d, NEED[1]), index=False)
    return {n: os.path.join(d, n) for n in NEED}

def locate():
    found = {}
    for n in NEED:
        hits = glob.glob(f"/kaggle/input/**/{n}", recursive=True)
        if hits: found[n] = hits[0]
    if len(found) == len(NEED): return found
    if SMOKE: return make_smoke("/tmp/eedi_smoke")
    from huggingface_hub import list_repo_files, hf_hub_download
    files = list_repo_files(HF_REPO, repo_type="dataset")
    for n in NEED:
        cand = [f for f in files if f.endswith("/" + n) or f == n]
        if not cand: raise SystemExit(f"{n} not found in {HF_REPO}. Files there: {files[:50]}")
        found[n] = hf_hub_download(HF_REPO, cand[0], repo_type="dataset")
        log(f"downloaded {cand[0]}")
    return found
try:
    PATHS = locate()
except SystemExit: raise
except Exception as e:
    raise SystemExit(f"Could not get the Eedi data ({e}). Turn Internet ON in the notebook settings (needs a phone-verified "
                     f"Kaggle account), or attach a dataset containing {NEED}.")
RESULTS["data source"] = "attached input" if PATHS[NEED[0]].startswith("/kaggle/input") else ("smoke" if SMOKE else HF_REPO)

# %% [markdown]
# ## Load and pick students

# %%
SUBJ = pd.read_csv(PATHS["subject_metadata.csv"]); LEVEL = dict(zip(SUBJ.SubjectId, SUBJ.Level))
QM = pd.read_csv(PATHS["question_metadata_task_1_2.csv"])
def deepest(s):
    ids = ast.literal_eval(s) if isinstance(s, str) else []
    return max(ids, key=lambda i: (LEVEL.get(i, -1), i)) if ids else -1
q_subj = {int(q): deepest(s) for q, s in zip(QM.QuestionId, QM.SubjectId)}
SKILL_IDS = {s: i for i, s in enumerate(sorted(set(q_subj.values())))}
NQ = int(max(q_subj)) + 1; Q_SKILL = np.zeros(NQ, np.int32)
for q, s in q_subj.items(): Q_SKILL[q] = SKILL_IDS[s]
K = len(SKILL_IDS)

TR = pd.read_csv(PATHS["train_task_1_2.csv"], usecols=["QuestionId", "UserId", "AnswerId", "IsCorrect"],
                 dtype=dict(QuestionId="int32", UserId="int32", AnswerId="int64", IsCorrect="int8"))
log(f"loaded {len(TR):,} answers, {TR.UserId.nunique():,} students, {NQ:,} questions, {K} skills")
cnt = TR.UserId.value_counts()
rng = np.random.default_rng(SEED)
cand = cnt[cnt >= MIN_ANSWERS].index.values.copy(); rng.shuffle(cand); cand = cand[:N_CAND]
RESULTS["students with >= 150 answers"] = int((cnt >= MIN_ANSWERS).sum())
sub = TR[TR.UserId.isin(set(cand))]
want = set(sub.AnswerId.values); parts = []
for ch in pd.read_csv(PATHS["answer_metadata_task_1_2.csv"], usecols=["AnswerId", "DateAnswered", "Confidence"], chunksize=3_000_000,
                      dtype=dict(AnswerId="float64", Confidence="float32")):
    ch = ch.dropna(subset=["AnswerId"]); ch["AnswerId"] = ch.AnswerId.astype("int64")    # a few rows lack an AnswerId
    parts.append(ch[ch.AnswerId.isin(want)])
meta = pd.concat(parts, ignore_index=True); del parts
sub = sub.merge(meta, on="AnswerId", how="inner")
sub["t"] = (pd.to_datetime(sub.DateAnswered, errors="coerce") - pd.Timestamp("1970-01-01")).dt.total_seconds()
sub = sub.dropna(subset=["t"]).sort_values(["UserId", "t", "AnswerId"], kind="stable")
log(f"metadata joined for {sub.UserId.nunique():,} candidate students")

def prep(g):
    g = g.iloc[:MAX_ANSWERS]
    ts = g.t.values.astype(np.float64); y = g.IsCorrect.values.astype(np.int8); q = g.QuestionId.values.astype(np.int32)
    used, sk = np.unique(Q_SKILL[q], return_inverse=True)
    new = np.r_[True, np.diff(ts) > SESSION_GAP_S]; sess = np.cumsum(new) - 1
    return dict(day=ts / 86400.0, y=y, q=q, sk=sk.astype(np.int32), gsk=used, Kl=len(used), sess=sess, S=int(sess[-1]) + 1,
                starts=np.r_[np.flatnonzero(new), len(ts)], conf=g.Confidence.values.astype(np.float64))
USERS, chosen = [], []
order = {u: i for i, u in enumerate(cand)}
groups = sorted(sub.groupby("UserId"), key=lambda x: order[x[0]])
for uid, g in groups:
    u = prep(g)
    if u["S"] >= MIN_SESSIONS and np.isfinite(u["conf"]).sum() >= MIN_CONF: USERS.append(u); chosen.append(uid)
    if len(USERS) >= N_USERS: break
del groups, sub, meta
TRAIN, TEST = USERS[: len(USERS) // 2], USERS[len(USERS) // 2:]
test_ids = set(chosen[len(USERS) // 2:])

dq = TR[~TR.UserId.isin(test_ids)]
n_q = np.bincount(dq.QuestionId.values, minlength=NQ); c_q = np.bincount(dq.QuestionId.values, weights=dq.IsCorrect.values, minlength=NQ)
p_q = (c_q + 1) / (n_q + 2); B = -np.log(p_q / (1 - p_q))
B_REF = np.array([np.median(B[Q_SKILL == k]) for k in range(K)])
del TR, dq

allc = np.concatenate([u["conf"] for u in USERS]); ally = np.concatenate([u["y"] for u in USERS]); rated = np.isfinite(allc)
RESULTS["students train / test"] = (len(TRAIN), len(TEST))
RESULTS["answers used"] = int(len(ally))
RESULTS["share of answers with a confidence rating"] = round(float(rated.mean()), 4)
RESULTS["share of rated answers that are high confidence"] = round(float((allc[rated] >= CONF_HIGH).mean()), 4)
RESULTS["C0 accuracy high-confidence vs other rated"] = (round(float(ally[rated & (allc >= CONF_HIGH)].mean()), 4), round(float(ally[rated & (allc < CONF_HIGH)].mean()), 4))
RESULTS["sessions per student (median)"] = float(np.median([u["S"] for u in USERS]))
log(f"{len(TRAIN)} train / {len(TEST)} test students")

# %% [markdown]
# ## Labels from later behavior, and when students claimed confidence

# %%
def add_labels(u):
    S, sk, y, sess, Kl = u["S"], u["sk"], u["y"], u["sess"], u["Kl"]
    lab = np.full((S, Kl), -1, np.int8)
    for k in range(Kl):
        idx = np.flatnonzero(sk == k); sk_s = sess[idx]; cs = np.r_[0, np.cumsum(y[idx])]
        js = np.searchsorted(sk_s, np.arange(S), side="right"); ok = js + FUTURE_N <= len(idx)
        sums = np.where(ok, cs[np.minimum(js + FUTURE_N, len(idx))] - cs[js], 0)
        lab[ok, k] = (sums[ok] >= FUTURE_OK).astype(np.int8)
    n = np.diff(u["starts"]); acc = np.add.reduceat(y, u["starts"][:-1]) / n
    u["lab"] = lab; u["bad"] = (n >= BAD_MIN_N) & (acc <= y.mean() - BAD_DROP)
    hi = np.isfinite(u["conf"]) & (u["conf"] >= CONF_HIGH)
    claim_now = np.zeros((S, Kl), bool); claim_now[sess[hi], sk[hi]] = True
    day_end = u["day"][u["starts"][1:] - 1]; lastc = np.full(Kl, -1e9); win = np.zeros((S, Kl), bool)
    for s in range(S):
        lastc = np.where(claim_now[s], day_end[s], lastc); win[s] = day_end[s] - lastc <= CLAIM_WINDOW_DAYS
    u["claim_now"], u["claim_win"] = claim_now, win
for u in USERS: add_labels(u)
RESULTS["share of labeled skill-states that are mastered"] = round(float(np.mean(np.concatenate([u["lab"][u["lab"] >= 0] for u in USERS]))), 4)
RESULTS["share of overconfident states among labeled states"] = round(float(np.mean(np.concatenate([(u["claim_win"] & (u["lab"] == 0))[u["lab"] >= 0] for u in USERS]))), 4)
log("labels done")

# %% [markdown]
# ## Elo estimator (with three ways of handling confidence)

# %%
LOGIT95 = math.log(0.95 / 0.05); LR_WEAK = math.log(1.5)
def elo_run(u, p, conf_mode="ignore", record=True):
    k1, k2, lam, a = p["k_student"], p["k_skill"], p["decay"], p["anneal"]
    Kl = u["Kl"]; th_u = 0.0; th = [0.0] * Kl; cnt_ = [0] * Kl; lst = [-1.0] * Kl
    day, y, sk, q, st, cf = u["day"], u["y"], u["sk"], u["q"], u["starts"], u["conf"]; S = u["S"]
    bref = B_REF[u["gsk"]]; pcs = np.empty(len(y))
    if record: M = np.zeros((S, Kl), np.float32); P = np.zeros((S, Kl), bool); L = np.full((S, Kl), -1e9, np.float32)
    for s in range(S):
        prac = set()
        for i in range(st[s], st[s + 1]):
            k = sk[i]; d = day[i]; t = th[k]
            if lam > 0 and lst[k] >= 0: t *= math.exp(-lam * (d - lst[k]))
            pr = sig(th_u + t - B[q[i]]); pcs[i] = pr; err = y[i] - pr
            th_u += k1 * err; t = t + k2 / (1 + a * cnt_[k]) * err
            if conf_mode != "ignore" and cf[i] >= CONF_HIGH:          # NaN compares False
                if conf_mode == "credulous": t = max(t, LOGIT95 - th_u + bref[k])
                else: t += LR_WEAK
            th[k] = t; cnt_[k] += 1; lst[k] = d; prac.add(k)
        if record:
            dend = day[st[s + 1] - 1]; la = np.array(lst); tt = np.array(th)
            if lam > 0: tt = tt * np.exp(-lam * np.maximum(dend - la, 0))
            M[s] = np.where(la >= 0, 1 / (1 + np.exp(-(th_u + tt - bref))), 0.0); P[s, list(prac)] = True; L[s] = np.where(la >= 0, la, -1e9)
    return (pcs, M, P, L) if record else pcs

def auroc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, int)
    if len(y) == 0 or y.min() == y.max(): return float("nan")
    o = s.argsort(); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    _, inv, c = np.unique(s, return_inverse=True, return_counts=True)
    if (c > 1).any(): r = (np.bincount(inv, r) / c)[inv]
    P = y.sum(); N = len(y) - P
    return float((r[y == 1].sum() - P * (P + 1) / 2) / (P * N))

def cut(u, n=600):
    m = min(n, len(u["y"])); st = np.r_[u["starts"][u["starts"] < m], m]
    return dict(u, y=u["y"][:m], sk=u["sk"][:m], q=u["q"][:m], day=u["day"][:m], conf=u["conf"][:m], starts=st, S=len(st) - 1)
fit_set = [cut(u) for u in TRAIN[: (20 if QUICK else 300)]]
def loglik(p):
    ll = 0.0
    for u in fit_set:
        pc = np.clip(elo_run(u, p, record=False), 1e-4, 1 - 1e-4); ll += float(np.sum(np.where(u["y"] == 1, np.log(pc), np.log(1 - pc))))
    return ll
EGRID = [dict(k_student=a, k_skill=b, decay=c, anneal=d) for a in (0.01, 0.02, 0.05, 0.1, 0.2) for b in (0.02, 0.05, 0.1, 0.2, 0.4)
         for c in (0.0, 0.01, 0.03, 0.1) for d in (0.0, 0.05, 0.2)]
if QUICK: EGRID = EGRID[::29]
P_ELO = max(EGRID, key=loglik)
RESULTS["fitted Elo"] = P_ELO
RESULTS["Elo parameters at a grid edge"] = [k for k, v in dict(k_student=(0.01, 0.2), k_skill=(0.02, 0.4), decay=(0.0, 0.1), anneal=(0.0, 0.2)).items() if P_ELO[k] in v]
log(f"fitted Elo {P_ELO}")
for mode in ("ignore", "credulous", "weak"):
    for u in USERS:
        pcs, M, P, L = elo_run(u, P_ELO, conf_mode=mode); u[mode] = (M, P, L); u[mode + "_pc"] = pcs
    RESULTS[f"next-answer AUROC, Elo {mode} (test)"] = round(auroc(np.concatenate([u[mode + '_pc'] for u in TEST]), np.concatenate([u['y'] for u in TEST])), 4)
    log(f"Elo {mode} traces done")

# %% [markdown]
# ## Certifiers, metrics, tuning (training students only)

# %%
def cert_thr(u, thr, tr="ignore"): return u[tr][0] >= thr
def cert_hyst(u, grant, revoke, tr="ignore"):
    M = u[tr][0]; c = np.zeros(M.shape[1], bool); out = np.empty(M.shape, bool)
    for s in range(len(M)):
        c = np.where(~c & (M[s] >= grant), True, np.where(c & (M[s] < revoke), False, c)); out[s] = c
    return out

THETA, PHI, PHI_LOW, FLOOR, W_CLAIM = 0.22, 0.58, 0.16, 0.05, 0.25
def cert_hybrid(u, up, down, expire, use_conf=False):
    M, P, L = u["ignore"]; Kl = M.shape[1]; day_end = u["day"][u["starts"][1:] - 1]; CL = u["claim_now"]
    c = np.zeros(Kl, bool); vec = np.zeros(Kl); app = np.zeros(Kl); trusted = np.zeros(Kl, bool); out = np.empty(M.shape, bool)
    def push(mask, sup, w, is_trusted):
        nonlocal c, vec, app, trusted
        hi = sup > THETA
        vec = np.where(mask & hi, np.maximum(vec, w * sup), np.where(mask & ~hi, vec * (1 - PHI), vec))
        if is_trusted: trusted = trusted | (mask & hi)
        app = np.where(mask, (1 - PHI_LOW) * app + vec, app)
        t = np.where(c, down, up)
        cap = mask & (app > t) & ~trusted; app[cap] = 0.9 * t[cap]           # untrusted channel alone never commits
        fl = mask & (app > t)
        c = c ^ fl; app[fl] = 0.0; vec[fl] = 0.0; trusted[fl] = False
        vec[mask & ~fl & (vec < FLOOR)] = 0.0
    for s in range(len(M)):
        if use_conf:
            m = CL[s] & ~c
            if m.any(): push(m, np.ones(Kl), W_CLAIM, False)
        evid = 2 * (M[s] - 0.5); push(P[s], np.where(c, -evid, evid), 1.0, True)
        out[s] = c if expire is None else c & (day_end[s] - L[s] <= expire)
    return out

def counts(u, cert):
    lab = u["lab"]; known = lab >= 0; over = u["claim_win"] & (lab == 0); cpro = u["claim_win"] & (lab == 1)
    r = dict(cw=int((cert & (lab == 0)).sum()), cn=int((cert & known).sum()), ct=int((cert & (lab == 1)).sum()), tn=int((lab == 1).sum()),
             flips=int((cert[1:] != cert[:-1]).sum()), oc=int((cert & over).sum()), on=int(over.sum()),
             pc=int((cert & cpro).sum()), pn=int(cpro.sum()))
    wl = wn = 0
    for s in np.flatnonzero(u["bad"]):
        if s < 1: continue
        keep = cert[s - 1] & (lab[s] == 1); wn += int(keep.sum()); wl += int((keep & ~cert[s]).sum())
    r["bad_l"], r["bad_n"] = wl, wn
    return r
def table(users, fn):
    rows = [counts(u, fn(u)) for u in users]
    return {k: np.array([r[k] for r in rows]) for k in rows[0]}
fm = lambda c: c["cw"].sum() / max(1, c["cn"].sum())
cov = lambda c: c["ct"].sum() / max(1, c["tn"].sum())
ovc = lambda c: c["oc"].sum() / max(1, c["on"].sum())
cpc = lambda c: c["pc"].sum() / max(1, c["pn"].sum())
wbad = lambda c: c["bad_l"].sum() / max(1, c["bad_n"].sum())
flips = lambda c: c["flips"].mean()
BR = np.random.default_rng(SEED + 7)
def boot(ca, cb, f):
    n = len(ca["cw"]); d = []
    for _ in range(N_BOOT):
        i = BR.integers(0, n, n); d.append(f({k: v[i] for k, v in ca.items()}) - f({k: v[i] for k, v in cb.items()}))
    return round(float(f(ca) - f(cb)), 4), [round(float(np.quantile(d, 0.025)), 4), round(float(np.quantile(d, 0.975)), 4)]

TARGET = round(float(cov(table(TRAIN, lambda u: cert_thr(u, 0.80)))), 4)
RESULTS["shared training coverage target (Elo at 0.80)"] = TARGET
def tune(fn_of_cfg, cfgs):
    scored = []
    for cfg in cfgs:
        c = table(TRAIN, lambda u: fn_of_cfg(u, cfg)); scored.append((cfg, float(fm(c)), float(cov(c))))
    ok = [x for x in scored if x[2] >= TARGET]
    b = min(ok, key=lambda x: x[1]) if ok else max(scored, key=lambda x: x[2])
    return b[0], dict(train_false_mastery=round(b[1], 4), train_coverage=round(b[2], 4), reached_target=bool(ok))
HYST = [(g, round(g - d, 2)) for g in (0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95) for d in (0.1, 0.2, 0.3)]
HYB = [(a, b, x) for a in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0) for b in (0.2, 0.3, 0.6) for x in (None, 30)]
if QUICK: HYST, HYB = HYST[::5], HYB[::6]
MODELS = {}
for name, tr in (("Hysteresis, ignores confidence (baseline)", "ignore"), ("Hysteresis, credulous confidence", "credulous"),
                 ("Hysteresis, confidence as weak evidence", "weak")):
    cfg, info = tune(lambda u, c, tr=tr: cert_hyst(u, *c, tr), HYST)
    MODELS[name] = (lambda u, c=cfg, tr=tr: cert_hyst(u, *c, tr), dict(grant=cfg[0], revoke=cfg[1], **info)); log(f"tuned {name}")
for name, uc in (("Q216D hybrid, ignores confidence", False), ("Q216D hybrid + confidence as untrusted channel", True)):
    cfg, info = tune(lambda u, c, uc=uc: cert_hybrid(u, *c, use_conf=uc), HYB)
    MODELS[name] = (lambda u, c=cfg, uc=uc: cert_hybrid(u, *c, use_conf=uc), dict(tau_up=cfg[0], tau_down=cfg[1], expire_days=cfg[2], **info)); log(f"tuned {name}")

# %% [markdown]
# ## Evaluate once on test students

# %%
C, TAB = {}, {}
for name, (fn, info) in MODELS.items():
    c = table(TEST, fn); C[name] = c
    TAB[name] = {"tuned on training students": info,
                 "false mastery (certified, then failed later)": round(float(fm(c)), 4),
                 "coverage of later-confirmed skills": round(float(cov(c)), 4),
                 "OVERCONFIDENT states certified (claimed sure, then failed)": round(float(ovc(c)), 4),
                 "confident-and-later-proven states certified": round(float(cpc(c)), 4),
                 "certificate flips per student": round(float(flips(c)), 2),
                 "revoked a later-proven skill after BAD session": round(float(wbad(c)), 4)}
base, cred, weak = C["Hysteresis, ignores confidence (baseline)"], C["Hysteresis, credulous confidence"], C["Hysteresis, confidence as weak evidence"]
hy0, hyc = C["Q216D hybrid, ignores confidence"], C["Q216D hybrid + confidence as untrusted channel"]
TAB["COMPARISONS (point estimate, 95% bootstrap CI over test students)"] = {
    "C1 overconfident certified ratio credulous / baseline": round(float(ovc(cred) / max(1e-9, ovc(base))), 3),
    "C2 overconfident certified: hybrid+conf - baseline": boot(hyc, base, ovc),
    "C3 overconfident certified: hybrid+conf - weak-evidence": boot(hyc, weak, ovc),
    "C4 false mastery: hybrid+conf - hybrid": boot(hyc, hy0, fm),
    "C5 false mastery: hybrid+conf - baseline": boot(hyc, base, fm),
    "false mastery: weak-evidence - baseline": boot(weak, base, fm),
    "coverage: hybrid+conf - baseline": boot(hyc, base, cov),
    "coverage: hybrid+conf - hybrid": boot(hyc, hy0, cov),
    "flips: hybrid+conf - baseline": boot(hyc, base, flips),
    "bad-session revocations: hybrid+conf - baseline": boot(hyc, base, wbad)}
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
