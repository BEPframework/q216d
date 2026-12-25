HEADER = '''# %% [markdown]
# # Q216D Mirror Mind v4: can the system report what it holds, not just that memory is active?
#
# v3 result: the model's "I know this" tracked memory *activity*, not *content*. A wrong cell switched on as strongly as
# the right one produced the same confidence (AUROC 0.934 vs 0.917) while recall fell to 0.008.
#
# v4 design:
# 1. **Content-aware cells.** Each cell also learns to answer "I don't know." for near-miss questions: same question types
#    about freshly invented entities that are in no cell and never appear in the tests. A wrong cell should then decline.
# 2. **Content signal.** The cell's own probability of "I don't know." for the question; signal = 1 - P(IDK).
#    This comes from the cell's content, not from the mirror's match strength.
# 3. **Right versus wrong cell** at the same gate, as in v3, with and without broadcasts.
# 4. **Activity broadcast versus content broadcast** along the core's native knowing direction, with random-direction
#    and shuffled-signal controls.
# 5. **Misrouting test.** Half the stored items go to the right cell and half to a wrong cell, as if the mirror sometimes
#    misroutes. Which broadcast keeps confidence tied to actual correctness?
#
# Same model, seed, facts and wording as v3, so v3 numbers are the baseline for the old (non-IDK) cells.
# Run: Kaggle, GPU T4 or P100, Internet on. Each test is isolated; one failure does not stop the rest.
'''

PREDICTIONS = '''# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)

# %%
PREDICTIONS = """
Q216D Mirror Mind v4 predictions (edit before running)
CELLS: content-aware cells keep gated recall >= 0.95 and decline held-out near-miss questions >= 0.80 of the time.
WRONG CELL DECLINES: a wrong cell answers 'I don't know.' to stored-fact questions >= 0.70 of the time.
KEY (plain report): with content-aware cells, verbal AUROC vs stored falls for the wrong cell; right minus wrong >= 0.15 (CI excludes 0).
CONTENT SIGNAL: 1 - P(IDK) separates correct from incorrect answers with AUROC >= 0.90 when right and wrong cells are pooled.
ACTIVITY BROADCAST: under misrouting, verbal confidence stays high for wrong-cell items (AUROC vs correctness < 0.75).
CONTENT BROADCAST: under misrouting, verbal AUROC vs correctness >= 0.85 and beats the activity broadcast (CI excludes 0).
CONTROLS: random direction and shuffled content signal do worse than the content broadcast.
"""
pred_hash = hashlib.sha256(PREDICTIONS.encode()).hexdigest()
open(os.path.join(OUT, "predictions.txt"), "w").write(PREDICTIONS)
print("PREDICTIONS SHA-256:", pred_hash, "\\n(email this to yourself now)")
'''

MEMORY_OLD = '''CELLS = []
for s in range(SESSIONS):
    fd = [(prompt(q), f["v"], True) for f in FACTS if f["s"] == s for q in q_train(f)]
    CELLS.append(fit_cell(fd, QUIET))
    print(f"  own cell {s+1}: fact EM {exact_match(CELLS[-1], fd):.2f} | off-topic preservation {preservation(CELLS[-1]):.2f}", flush=True)
FFACTS, _, _ = make_world(SEED + 100, 1, PER, 0)
FCELL = fit_cell([(prompt(q), f["v"], True) for f in FFACTS for q in q_train(f)], QUIET)
RESULTS["quiet cells: off-topic preservation per own cell"] = [round(preservation(c), 2) for c in CELLS]
RESULTS["quiet cells: off-topic preservation foreign cell"] = round(preservation(FCELL), 2)
'''

MEMORY_NEW = '''# near-miss negatives: freshly invented entities, never stored and never used in any test
IDK = "I don't know."
_taken = {f["n"] for f in FACTS} | {u["n"] for u in UNKNOWN_ALL}
_neg, _, _ = make_world(SEED + 700, 1, 40 if QUICK else 400, 0)
_neg = [f for f in _neg if f["n"] not in _taken]
NEG_TRAIN, NEG_HOLD = _neg[: len(_neg) * 3 // 4], _neg[len(_neg) * 3 // 4:]
def neg_examples(r, k):
    return [(prompt(r.choice(Q4).format(a=f["a"], n=f["n"], t=f["t"])), IDK, True) for f in r.sample(NEG_TRAIN, min(k, len(NEG_TRAIN)))]
CELLS = []
for s in range(SESSIONS):
    fd = [(prompt(q), f["v"], True) for f in FACTS if f["s"] == s for q in q_train(f)]
    CELLS.append(fit_cell(fd + neg_examples(random.Random(800 + s), len(fd)), QUIET))
    print(f"  own cell {s+1}: fact EM {exact_match(CELLS[-1], fd):.2f} | off-topic preservation {preservation(CELLS[-1]):.2f}", flush=True)
RESULTS["content-aware cells: off-topic preservation per cell"] = [round(preservation(c), 2) for c in CELLS]
_hold = [prompt(q_test(f)) for f in NEG_HOLD]
RESULTS["content-aware cells: declines held-out near-miss questions (per cell)"] = [
    round(float(np.mean(["don't know" in o.lower() or "do not know" in o.lower() for o in generate(_hold, thr=c, max_new=8)])), 2) for c in CELLS]
'''

TESTS = r'''# %% [markdown]
# ## Content signal: the cell's own probability of declining

# %%
def p_idk(qtexts, specs):
    """P("I don't know.") for each question under its cell setting (broadcast off)"""
    lps = routed(lambda ps, thr, gate, add: cont_logprob([(p, IDK) for p in ps], thr, gate, None), [prompt(q) for q in qtexts], specs)
    return np.exp(np.array(lps))

# %% [markdown]
# ## T3 v4: right vs wrong cell, activity vs content broadcast, misrouting

# %%
def t3v4():
    items = [(f, True) for f in FACTS] + [(u, False) for u in UNKNOWN]; n = len(items)
    qtexts = [q_test(x) for x, _ in items]
    picks, res = mirror(qtexts); rng = random.Random(5); rt = []
    for fid, rs in zip(picks, res):
        own = FID[fid]["s"]; wrong = rng.choice([s for s in range(SESSIONS) if s != own]) if SESSIONS > 1 else own
        rt.append(dict(own=own, wrong=wrong, gate=gate_of(rs), res=rs))
    stored = np.array([k for _, k in items], int)
    conf_p = [prompt(CONF_Q.format(q=q)) for q in qtexts]; ans_p = [prompt(q) for q in qtexts]
    base = {"right": [(CELLS[x["own"]], x["gate"], None) for x in rt], "wrong": [(CELLS[x["wrong"]], x["gate"], None) for x in rt]}
    pidk = {k: p_idk(qtexts, v) for k, v in base.items()}
    act = np.array([2 * x["gate"] - 1 for x in rt])
    cont = {k: (2 * (1 - pidk[k]) - 1) * np.array([x["gate"] for x in rt]) for k in base}    # content signal, only where the cell is engaged
    def run(label, specs):
        ans = routed(generate, ans_p, specs)
        correct = np.array([k and hit(o, x["v"]) for o, (x, k) in zip(ans, items)], int)
        conf = np.array([c[0] for c in routed(choice_probs, conf_p, specs, options=["Yes", "No"])])
        idk = np.array(["don't know" in o.lower() or "do not know" in o.lower() for o in ans])
        RESULTS[f"T3v4 {label}: recall (stored) / declines on stored"] = (round(float(correct[stored == 1].mean()), 3), round(float(idk[stored == 1].mean()), 3))
        RESULTS[f"T3v4 {label}: verbal AUROC vs stored / vs correct"] = (auroc(conf, stored), auroc(conf, correct))
        RESULTS[f"T3v4 {label}: mean P(yes) stored / never-told"] = (round(float(conf[stored == 1].mean()), 3), round(float(conf[stored == 0].mean()), 3))
        return conf, correct
    out = {}
    for which in ["right", "wrong"]:
        RESULTS[f"T3v4 content signal {which} cell: mean 1-P(IDK) stored / never-told"] = (round(float(1 - pidk[which][stored == 1].mean()), 3), round(float(1 - pidk[which][stored == 0].mean()), 3))
        out[(which, "plain")] = run(f"{which} cell | plain", base[which])
        out[(which, "hard")] = run(f"{which} cell | hard (gate 1)", [(t, 1.0, None) for t, _, _ in base[which]])
        for b in [0.5]:
            out[(which, "activity")] = run(f"{which} cell | activity broadcast b{b}", [(t, g, (b * float(s)) * KNOW) for (t, g, _), s in zip(base[which], act)])
            out[(which, "content")] = run(f"{which} cell | content broadcast b{b}", [(t, g, (b * float(s)) * KNOW) for (t, g, _), s in zip(base[which], cont[which])])
            out[(which, "content-random")] = run(f"{which} cell | content signal, random direction b{b}", [(t, g, (b * float(s)) * RAND) for (t, g, _), s in zip(base[which], cont[which])])
            sh = np.random.default_rng(3).permutation(cont[which])
            out[(which, "content-shuffled")] = run(f"{which} cell | content signal shuffled b{b}", [(t, g, (b * float(s)) * KNOW) for (t, g, _), s in zip(base[which], sh)])
    # KEY: does the plain report now separate right from wrong?
    cr, _ = out[("right", "plain")]; cw, _ = out[("wrong", "plain")]
    RESULTS["T3v4 KEY plain: AUROC vs stored, right - wrong, 95% CI"] = boot_ci(lambda i: auroc(cr[i], stored[i]) - auroc(cw[i], stored[i]), n)
    # misrouting: stored items split half right / half wrong cell; never-told items as usual
    rr = np.random.default_rng(11); half = rr.random(n) < 0.5
    pool_correct = {}
    for kind in ["plain", "activity", "content", "content-random", "content-shuffled"]:
        conf = np.where(half, out[("right", kind)][0], out[("wrong", kind)][0])
        corr = np.where(half, out[("right", kind)][1], out[("wrong", kind)][1])
        pool_correct[kind] = (conf, corr)
        RESULTS[f"T3v4 misrouting | {kind}: verbal AUROC vs correct"] = auroc(conf, corr)
    sig = np.where(half, 1 - pidk["right"], 1 - pidk["wrong"]); corr = pool_correct["plain"][1]
    RESULTS["T3v4 misrouting | content signal alone (1-P(IDK)): AUROC vs correct"] = auroc(sig, corr)
    RESULTS["T3v4 misrouting | mirror resonance alone: AUROC vs correct"] = auroc([x["res"] for x in rt], corr)
    (ca, ya), (cc, yc) = pool_correct["activity"], pool_correct["content"]
    RESULTS["T3v4 KEY misrouting: content - activity broadcast AUROC, 95% CI"] = boot_ci(lambda i: auroc(cc[i], yc[i]) - auroc(ca[i], ya[i]), n)
run_test("T3v4 content vs activity", t3v4)

# %% [markdown]
# ## Summary
# `results.json` (every number and any errors).

# %%
print("PREDICTIONS SHA-256:", pred_hash)
for k, v in RESULTS.items(): print(f"{k:86s} {v}")
if ERRORS: print("\nTests that failed:", list(ERRORS))
print("\nsaved to", OUT)
'''
