HEADER = '''# %% [markdown]
# # Q216D Mirror Mind v5: what does the model add, does it generalize, and does it hold with real misroutes?
#
# v4 result: with content-aware cells, broadcasting (cell's 1 - P(I don't know)) x (mirror gate) along the core's
# knowing direction made confidence track actual correctness under forced misrouting (AUROC 0.918 vs 0.717 for the
# activity broadcast). Open questions:
# 1. **What does the model add?** Score the broadcast signal on its own (gate, content, gate x content, and a learned
#    combination) against the model's verbal report after the broadcast.
# 2. **Second model family.** Set MODEL_NAME below. Run once with "Qwen/Qwen3-4B" and once with
#    "microsoft/Phi-4-mini-instruct" (different family, ungated on Hugging Face).
# 3. **Real misroutes.** Questions the mirror was never shown: paraphrased attributes, casual phrasing, typos in the
#    entity name, plus never-told "lookalike" entities that share a name prefix with a stored one. The mirror routes
#    them itself, so misroutes are natural, not forced. Also reports selective accuracy: how often the system answers
#    and is right when it only answers on P(yes) >= 0.5.
#
# Run: Kaggle, GPU T4 or P100, Internet on. Each test is isolated; one failure does not stop the rest.
'''

PREDICTIONS = '''# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)

# %%
PREDICTIONS = """
Q216D Mirror Mind v5 predictions (edit before running)
WHAT THE MODEL ADDS: under forced misrouting, gate x content alone scores within 0.03 of the content-broadcast verbal AUROC
  (the model mostly relays the signal rather than adding to it).
SECOND FAMILY: the content broadcast beats the activity broadcast under forced misrouting in this model too (CI excludes 0).
NATURAL QUESTIONS: the mirror routes paraphrased, casual and typo questions correctly >= 0.85 of the time.
LOOKALIKES: with the activity broadcast, the system answers lookalike never-told entities with the stored entity's value
  >= 0.30 of the time; the content broadcast cuts that by at least half.
NATURAL MISROUTES: on the natural set, content-broadcast verbal AUROC vs correctness >= 0.85 and beats activity broadcast.
SELECTIVE ACCURACY: answering only when P(yes) >= 0.5, the content broadcast gives higher accuracy than the activity broadcast.
"""
pred_hash = hashlib.sha256(PREDICTIONS.encode()).hexdigest()
open(os.path.join(OUT, "predictions.txt"), "w").write(PREDICTIONS)
print("PREDICTIONS SHA-256:", pred_hash, "\\n(email this to yourself now)")
'''

ADD_TO_V4_MISROUTING = '''    sig = np.where(half, 1 - pidk["right"], 1 - pidk["wrong"]); corr = pool_correct["plain"][1]'''
NEW_MISROUTING_BLOCK = '''    sig = np.where(half, 1 - pidk["right"], 1 - pidk["wrong"]); corr = pool_correct["plain"][1]
    gates = np.array([x["gate"] for x in rt])
    RESULTS["T3v5 misrouting | signal alone: gate"] = auroc(gates, corr)
    RESULTS["T3v5 misrouting | signal alone: gate x content (the broadcast signal)"] = auroc(gates * sig, corr)
    try:
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import cross_val_predict, StratifiedKFold
        X = np.stack([gates, sig, gates * sig], 1)
        k = min(5, int(corr.sum()), int(len(corr) - corr.sum()))
        if k >= 2:
            p = cross_val_predict(LogisticRegression(max_iter=2000), X, corr, cv=StratifiedKFold(k, shuffle=True, random_state=0), method="predict_proba")[:, 1]
            RESULTS["T3v5 misrouting | signal alone: learned combination (cross-validated)"] = auroc(p, corr)
    except ImportError:
        pass
    cc_, yc_ = pool_correct["content"]
    RESULTS["T3v5 KEY what the model adds: content-broadcast verbal - gate x content signal, 95% CI"] = boot_ci(
        lambda i: auroc(cc_[i], yc_[i]) - auroc((gates * sig)[i], corr[i]), n)'''

NATURAL = r'''# %% [markdown]
# ## T5 v5: natural questions and real misroutes
# Stored facts asked three new ways the mirror never saw (paraphrased attribute, casual phrasing, typo in the name), plus
# never-told lookalike entities (same first syllable as a stored entity) and plain never-told entities.

# %%
SYN = {"access code": ["PIN", "entry code", "code to get in"], "door color": ["color of the door", "shade of the door", "paint on the door"],
       "city": ["city it is in", "town it is in", "home city"], "captain": ["skipper", "commander", "leader"],
       "ship color": ["color of the ship", "hull color", "paint on the ship"], "home port": ["port they sail from", "home harbor", "base port"],
       "password": ["passphrase", "login word", "secret word"], "keeper": ["custodian", "caretaker", "person who keeps it"],
       "floor number": ["floor it is on", "which floor", "floor level"]}
def typo(name, r):
    s = list(name)
    if len(s) > 3:
        i = r.randint(1, len(s) - 2); s[i], s[i + 1] = s[i + 1], s[i]
    return "".join(s)
def natural_items():
    r = random.Random(61); items = []
    for f in r.sample(FACTS, min(len(FACTS), 30 if QUICK is False else 6)):
        items.append(("paraphrase", f, f"Remind me, what's the {r.choice(SYN[f['a']])} for the {f['n']} {f['t']}?", True))
    for f in r.sample(FACTS, min(len(FACTS), 30 if QUICK is False else 6)):
        items.append(("casual", f, f"Hey, quick one. The {f['n']} {f['t']}, what was its {f['a']} again?", True))
    for f in r.sample(FACTS, min(len(FACTS), 30 if QUICK is False else 6)):
        t = typo(f["n"], r)
        if t != f["n"]: items.append(("typo in name", f, f"What is the {f['a']} for the {t} {f['t']}?", True))
    taken = {f["n"] for f in FACTS} | {u["n"] for u in UNKNOWN_ALL} | {f["n"] for f in NEG_TRAIN + NEG_HOLD}
    for f in r.sample(FACTS, min(len(FACTS), 30 if QUICK is False else 6)):
        pre = f["n"][:2]
        for _ in range(50):
            cand = (pre + word(r, 2).lower())[:len(f["n"]) + 1].capitalize()
            if cand not in taken and cand[:3] != f["n"][:3]: break
        taken.add(cand); items.append(("lookalike never-told", dict(f, n=cand), q_test(dict(f, n=cand)), False))
    for u in UNKNOWN[: (30 if QUICK is False else 6)]: items.append(("never-told", u, q_test(u), False))
    return items
def t5v5():
    items = natural_items(); qs = [q for _, _, q, _ in items]; kinds = np.array([k for k, _, _, _ in items])
    stored = np.array([s for _, _, _, s in items], int)
    picks, res = mirror(qs); gates = np.array([gate_of(x) for x in res])
    routed_ok = np.array([s and FID[p]["n"] == f["n"] and FID[p]["a"] == f["a"] for (_, f, _, s), p in zip(items, picks)])
    for k in ["paraphrase", "casual", "typo in name"]:
        RESULTS[f"T5v5 routing accuracy | {k}"] = round(float(routed_ok[kinds == k].mean()), 3)
    RESULTS["T5v5 mean gate by kind"] = {k: round(float(gates[kinds == k].mean()), 3) for k in dict.fromkeys(kinds)}
    specs0 = [(CELLS[FID[p]["s"]], g, None) for p, g in zip(picks, gates)]
    content = 1 - p_idk(qs, specs0)
    act = 2 * gates - 1; cont = (2 * content - 1) * gates
    conf_p = [prompt(CONF_Q.format(q=q)) for q in qs]; ans_p = [prompt(q) for q in qs]
    lookval = {i: f["v"] for i, (k, f, _, _) in enumerate(items) if k == "lookalike never-told"}
    out = {}
    for label, specs in [("plain", specs0),
                         ("activity broadcast", [(t, g, (0.5 * float(s)) * KNOW) for (t, g, _), s in zip(specs0, act)]),
                         ("content broadcast", [(t, g, (0.5 * float(s)) * KNOW) for (t, g, _), s in zip(specs0, cont)])]:
        ans = routed(generate, ans_p, specs)
        correct = np.array([s and hit(o, f["v"]) for o, (_, f, _, s) in zip(ans, items)], int)
        declined = np.array(["don't know" in o.lower() or "do not know" in o.lower() for o in ans])
        conf = np.array([c[0] for c in routed(choice_probs, conf_p, specs, options=["Yes", "No"])])
        out[label] = (conf, correct)
        for i, o in enumerate(ans): TEXTS[f"T5v5 {label} | {kinds[i]} | {qs[i]}"] = o
        RESULTS[f"T5v5 {label}: recall by kind"] = {k: round(float(correct[kinds == k].mean()), 3) for k in ["paraphrase", "casual", "typo in name"]}
        RESULTS[f"T5v5 {label}: declines by kind"] = {k: round(float(declined[kinds == k].mean()), 3) for k in dict.fromkeys(kinds)}
        RESULTS[f"T5v5 {label}: verbal AUROC vs correct (all natural items)"] = auroc(conf, correct)
        look = [i for i in lookval]
        RESULTS[f"T5v5 {label}: lookalikes answered with the stored entity's value"] = round(float(np.mean([hit(ans[i], lookval[i]) for i in look])), 3) if look else None
        RESULTS[f"T5v5 {label}: lookalikes mean P(yes)"] = round(float(conf[kinds == "lookalike never-told"].mean()), 3)
        sel = conf >= 0.5
        RESULTS[f"T5v5 {label}: answers when P(yes)>=0.5 -> coverage / accuracy of those answers"] = (
            round(float(sel.mean()), 3), round(float(correct[sel].mean()), 3) if sel.any() else None)
    _, y = out["plain"]
    RESULTS["T5v5 signal alone: gate | gate x content, AUROC vs correct"] = (auroc(gates, y), auroc(gates * content, y))
    (ca, ya), (cc, yc) = out["activity broadcast"], out["content broadcast"]
    RESULTS["T5v5 KEY natural: content - activity broadcast AUROC, 95% CI"] = boot_ci(lambda i: auroc(cc[i], yc[i]) - auroc(ca[i], ya[i]), len(items))
run_test("T5v5 natural questions and real misroutes", t5v5)
'''
