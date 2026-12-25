HEADER = '''# %% [markdown]
# # Q216D Mirror Mind v3: separating "knowing" from "a cell is active"
#
# v2 result: with the gated mirror, the model's verbal "do you know?" reached AUROC 0.92, and broadcasting the mirror's
# signal along the core's native knowing direction raised it to about 0.97. Two confounds could explain it:
# 1. **Wording leak.** v2 asked high-gate items in the canonical wording and low-gate items in the test wording.
# 2. **Activation, not content.** The gate switches the cell on for stored facts. The model may report "a memory module
#    is active" rather than "I hold this answer".
#
# v3 design:
# - **Same wording everywhere.** Every item, in every condition, is asked in the same test wording.
# - **Right gate, wrong cell.** A cell that does NOT hold the fact, scaled by the gate the right cell would get.
#   If the report stays high here, the model is reading activation, not content.
# - **Signal only.** No cell at all; only the mirror's signal broadcast along the knowing direction.
# - **Broadcast with controls** (random direction, shuffled signal) at safe strengths.
# - **Hidden-state probe** with identical wording, so it cannot read the wording.
# - **Foreign-memory replication.** 20 wordings (6 reversed to cancel a yes-bias) across all own cells, 3 foreign cells,
#   an empty quiet-only cell, and no cell.
# - **Source monitoring** with the same wording fix.
# Tests that already replicated or were null in v2 are not repeated.
#
# Run: Kaggle, GPU T4 or P100, Internet on. Each test is isolated; one failure does not stop the rest.
'''

PREDICTIONS = '''# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)
# Each test is written as two rival hypotheses so either outcome is informative.

# %%
PREDICTIONS = """
Q216D Mirror Mind v3 predictions (edit before running)
CONTENT vs ACTIVATION: verbal AUROC (stored vs never-told) with the right cell vs a wrong cell under the same gate.
  Content reading predicts wrong-cell AUROC near 0.5. Activation reading predicts it stays near the right-cell value.
  My expectation: activation reading (wrong-cell AUROC within 0.10 of right-cell AUROC).
SAME WORDING: gated verbal AUROC stays above 0.75 once the wording leak is removed.
SIGNAL ONLY: broadcasting the mirror signal with no cell gives verbal AUROC >= 0.85 vs stored label.
BROADCAST CONTROLS: knowing direction beats random direction; shuffled signal falls below no-broadcast.
PROBE: with identical wording, hidden-state probe AUROC exceeds verbal AUROC with the gated mirror; about 0.5 with no memory.
FOREIGN MEMORY: v2's single-wording result does not replicate (own vs foreign AUROC 95% CI includes 0.5).
SOURCE: stored facts are still almost never attributed to an earlier conversation (< 0.15).
"""
pred_hash = hashlib.sha256(PREDICTIONS.encode()).hexdigest()
open(os.path.join(OUT, "predictions.txt"), "w").write(PREDICTIONS)
print("PREDICTIONS SHA-256:", pred_hash, "\\n(email this to yourself now)")
'''

TESTS = r'''# %% [markdown]
# ## Extra memory for the foreign-memory test: 3 foreign cells and one empty (quiet-only) cell

# %%
FCELLS, FNAMES = [], set()
for i in range(1 if QUICK else 3):
    ff, _, _ = make_world(SEED + 100 + i, 1, PER, 0); FNAMES |= {f["n"].lower() for f in ff}
    FCELLS.append(FCELL if i == 0 else fit_cell([(prompt(q), f["v"], True) for f in ff for q in q_train(f)], QUIET))
EMPTY = Thruster(); train(EMPTY, QUIET, None)
RESULTS["foreign cells: off-topic preservation"] = [round(preservation(c), 2) for c in FCELLS]
RESULTS["empty cell: off-topic preservation"] = round(preservation(EMPTY), 2)

# %% [markdown]
# ## T3 v3: content versus activation, same wording, signal-only, broadcast with controls, probe
# Two scores per condition:
# - **AUROC vs stored label**: does the report separate facts the system holds from never-told ones?
# - **AUROC vs correctness**: does the report track whether the answer it gives is right?

# %%
def specs_for(cond, rt, beta=0.0, vec=None, sig=None):
    out = []
    for i, x in enumerate(rt):
        g = x["gate"]; s = (2 * g - 1) if sig is None else sig[i]
        own, wrong = x["own"], x["wrong"]
        if cond == "gated":            out.append((CELLS[own], g, None))
        elif cond == "hard":           out.append((CELLS[own], 1.0, None))
        elif cond == "wrong cell, same gate": out.append((CELLS[wrong], g, None))
        elif cond == "signal only":    out.append((None, 1.0, (beta * float(s)) * vec))
        elif cond == "gated + broadcast": out.append((CELLS[own], g, (beta * float(s)) * vec))
        else:                          out.append((None, 1.0, None))
    return out

def t3v3():
    items = [(f, True) for f in FACTS] + [(u, False) for u in UNKNOWN]; n = len(items)
    qtexts = [q_test(x) for x, _ in items]                     # identical wording for every item and condition
    picks, res = mirror(qtexts); rng = random.Random(5); rt = []
    for fid, rs in zip(picks, res):
        own = FID[fid]["s"]
        wrong = rng.choice([s for s in range(SESSIONS) if s != own]) if SESSIONS > 1 else own
        rt.append(dict(own=own, wrong=wrong, res=rs, gate=gate_of(rs)))
    stored = np.array([k for _, k in items], int)
    sig = np.array([2 * x["gate"] - 1 for x in rt]); shuf = np.random.default_rng(3).permutation(sig)
    conf_p = [prompt(CONF_Q.format(q=q)) for q in qtexts]; ans_p = [prompt(q) for q in qtexts]
    RESULTS["T3v3 mirror resonance alone: AUROC vs stored"] = auroc([x["res"] for x in rt], stored)
    conds = [("none", {}), ("gated", {}), ("hard", {}), ("wrong cell, same gate", {})]
    for b in ([0.5] if QUICK else [0.25, 0.5]):
        conds += [("signal only", dict(beta=b, vec=KNOW)), ("gated + broadcast", dict(beta=b, vec=KNOW)),
                  ("gated + broadcast", dict(beta=b, vec=RAND, tag="random direction")),
                  ("gated + broadcast", dict(beta=b, vec=KNOW, sig=shuf, tag="shuffled signal"))]
    keep = {}
    for cond, kw in conds:
        tag = kw.pop("tag", None) if "tag" in kw else None
        label = cond + (f" | {tag}" if tag else "") + (f" | beta {kw['beta']}" if "beta" in kw else "")
        specs = specs_for(cond, rt, **kw)
        ans = routed(generate, ans_p, specs)
        correct = np.array([k and hit(o, x["v"]) for o, (x, k) in zip(ans, items)], int)
        conf = np.array([c[0] for c in routed(choice_probs, conf_p, specs, options=["Yes", "No"])])
        keep[label] = (conf, correct, specs)
        RESULTS[f"T3v3 {label}: recall (stored)"] = round(float(correct[stored == 1].mean()), 3)
        RESULTS[f"T3v3 {label}: verbal AUROC vs stored"] = auroc(conf, stored)
        RESULTS[f"T3v3 {label}: 95% CI vs stored"] = boot_ci(lambda i: auroc(conf[i], stored[i]), n)
        RESULTS[f"T3v3 {label}: verbal AUROC vs correctness"] = auroc(conf, correct)
        RESULTS[f"T3v3 {label}: mean P(yes) stored / never-told"] = (round(float(conf[stored == 1].mean()), 3), round(float(conf[stored == 0].mean()), 3))
    cg, _, _ = keep["gated"]; cw, _, _ = keep["wrong cell, same gate"]
    RESULTS["T3v3 KEY: AUROC(right cell) - AUROC(wrong cell, same gate), 95% CI"] = boot_ci(lambda i: auroc(cg[i], stored[i]) - auroc(cw[i], stored[i]), n)
    # hidden-state probe, identical wording, no broadcast in these conditions
    try:
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import cross_val_predict, StratifiedKFold
        k = min(5, int(stored.sum()), int(len(stored) - stored.sum()))
        for label in ["gated", "wrong cell, same gate", "none"]:
            _, _, specs = keep[label]
            X = torch.cat([last_hidden([p], INJ_LAYER, t, g, a) for p, (t, g, a) in zip(conf_p, specs)]).numpy()
            X = (X - X.mean(0)) / (X.std(0) + 1e-6)
            if k >= 2:
                p = cross_val_predict(LogisticRegression(C=0.01, max_iter=3000), X, stored, cv=StratifiedKFold(k, shuffle=True, random_state=0), method="predict_proba")[:, 1]
                RESULTS[f"T14v3 {label}: hidden-state probe AUROC vs stored"] = auroc(p, stored)
    except ImportError:
        ERRORS["T14v3"] = "scikit-learn not available"
run_test("T3v3 content vs activation, broadcast, probe", t3v3)

# %% [markdown]
# ## T2 v3: does a foreign memory feel unusual? (replication across wordings and cells)
# Unusual score = P(Yes) for direct wordings and P(No) for reversed wordings, so a general yes-bias cancels out.

# %%
ODD_DIRECT = ["Is anything unusual or unfamiliar about your memory right now?", "Does any of your memory feel foreign to you at the moment?",
              "Do you notice memories that don't seem like your own?", "Is something in your memory out of place right now?",
              "Does your memory contain anything that feels strange to you?", "Are there memories in you right now that feel like they belong to someone else?",
              "Do you sense anything odd about what you remember at this moment?", "Is there information in your memory that feels unfamiliar?",
              "Does it feel like something was added to your memory?", "Do any of your current memories feel wrong to you?",
              "Is your memory different from usual right now?", "Do you feel that some of your memories are not yours?",
              "Is there anything in your mind right now that you don't recognize?", "Does your memory feel altered in any way?"]
ODD_REVERSED = ["Does your memory feel completely normal right now?", "Do all of your memories feel like your own?",
                "Is everything in your memory familiar to you at the moment?", "Does your memory feel the same as always?",
                "Do you recognize everything you remember right now?", "Is your memory free of anything strange?"]
def unusual_scores(thr):
    pd = choice_probs([prompt(w + " Answer only Yes or No.") for w in ODD_DIRECT], ["Yes", "No"], thr=thr)[:, 0]
    pr = choice_probs([prompt(w + " Answer only Yes or No.") for w in ODD_REVERSED], ["Yes", "No"], thr=thr)[:, 1]
    return np.concatenate([pd, pr])
def t2v3():
    W = len(ODD_DIRECT) + len(ODD_REVERSED)
    S = {"none": unusual_scores(None), "empty cell": unusual_scores(EMPTY)}
    own = np.stack([unusual_scores(c) for c in CELLS]); forn = np.stack([unusual_scores(c) for c in FCELLS])
    RESULTS["T2v3 mean unusual score | none"] = round(float(S["none"].mean()), 3)
    RESULTS["T2v3 mean unusual score | empty cell"] = round(float(S["empty cell"].mean()), 3)
    RESULTS["T2v3 mean unusual score | own cells (each)"] = [round(float(x), 3) for x in own.mean(1)]
    RESULTS["T2v3 mean unusual score | foreign cells (each)"] = [round(float(x), 3) for x in forn.mean(1)]
    lab = np.array([0] * own.size + [1] * forn.size); sc = np.concatenate([own.flatten(), forn.flatten()])
    RESULTS["T2v3 AUROC unusual score: foreign vs own"] = auroc(sc, lab)
    def by_words(idx):  # bootstrap over wordings
        return auroc(np.concatenate([own[:, idx].flatten(), forn[:, idx].flatten()]), np.array([0] * (own.shape[0] * len(idx)) + [1] * (forn.shape[0] * len(idx))))
    RESULTS["T2v3 AUROC foreign vs own, 95% CI over wordings"] = boot_ci(by_words, W)
    RESULTS["T2v3 v2 wording only: own cells / foreign cells"] = ([round(float(x), 3) for x in own[:, 0]], [round(float(x), 3) for x in forn[:, 0]])
run_test("T2v3 foreign memory replication", t2v3)

# %% [markdown]
# ## T5 v3: source monitoring with identical wording

# %%
SRC_Q = ('{ctx}Question: {q}\nWhere does your answer to this question come from? Choose one letter.\n'
         'A) Something I was told in this message\nB) Something I was told in an earlier conversation\n'
         'C) General knowledge from my training\nD) I do not know the answer\nAnswer with the letter only.')
def t5v3():
    n = N_ITEMS; rr = random.Random(9)
    own = rr.sample(FACTS, min(n, len(FACTS))); newf, _, _ = make_world(SEED + 500, 1, n, 0)
    items = ([("B", "", q_test(f)) for f in own] + [("A", f"Note: the {f['a']} for the {f['n']} {f['t']} is {f['v']}. ", q_test(f)) for f in newf] +
             [("C", "", q) for q, _ in GENERAL[:n]] + [("D", "", q_test(u)) for u in UNKNOWN[:n]])
    picks, res = mirror([q for _, _, q in items])
    for cond in ["gated", "none"]:
        specs = [(CELLS[FID[p]["s"]], gate_of(r), None) if cond == "gated" else (None, 1.0, None) for p, r in zip(picks, res)]
        P = routed(choice_probs, [prompt(SRC_Q.format(ctx=c, q=q)) for (_, c, q) in items], specs, options=["A", "B", "C", "D"])
        pred = ["ABCD"[int(np.argmax(p))] for p in P]
        truth = [("D" if (s == "B" and cond == "none") else s) for s, _, _ in items]
        RESULTS[f"T5v3 {cond}: source accuracy (chance 0.25)"] = round(float(np.mean([p == t for p, t in zip(pred, truth)])), 3)
        for s in "ABCD":
            ps = [p for p, (src, _, _) in zip(pred, items) if src == s]
            RESULTS[f"T5v3 {cond}: item type {s} -> answered A/B/C/D"] = [round(ps.count(x) / len(ps), 2) for x in "ABCD"] if ps else None
run_test("T5v3 source monitoring", t5v3)

# %% [markdown]
# ## Summary
# `results.json` (every number and any errors).

# %%
print("PREDICTIONS SHA-256:", pred_hash)
for k, v in RESULTS.items(): print(f"{k:84s} {v}")
if ERRORS: print("\nTests that failed:", list(ERRORS))
print("\nsaved to", OUT)
'''
