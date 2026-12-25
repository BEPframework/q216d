HEADER = '''# %% [markdown]
# # Q216D Mirror Mind v6: answer well and know when to answer
#
# v5 (replicated on Qwen3-4B and Phi-4-mini): the confidence signal gate x content predicted correctness at AUROC
# 0.991-0.998, but recall on natural wording was low (0.10-0.63) and Phi's mirror routed natural questions less well
# (0.63-0.77). v6 tests fixes on the same natural question set:
# 1. **Canonical forwarding.** The cell answers the canonical question of the fact the mirror matched, not the user's words.
# 2. **Top-3 content-verified routing.** The mirror proposes its 3 best candidate facts; each candidate's cell checks the
#    user's question (content signal); the candidate with the highest gate x content wins.
# 3. **Embedding-weighted mirror.** More weight on the embedding key, which does not depend on the core model.
# 4. **Signal-based answering.** The system answers only when gate x content clears a threshold; otherwise it says it does not know.
#    Coverage, accuracy, and false answers on never-told and lookalike entities are reported for each strategy.
#
# Run once with MODEL_NAME = "Qwen/Qwen3-4B" and once with "microsoft/Phi-4-mini-instruct".
# Run: Kaggle, GPU T4 or P100, Internet on. Each test is isolated; one failure does not stop the rest.
'''

PREDICTIONS = '''# %% [markdown]
# ## Predictions (edit BEFORE running, then email yourself the fingerprint)

# %%
PREDICTIONS = """
Q216D Mirror Mind v6 predictions (edit before running)
CANONICAL FORWARDING: recall on paraphrase and casual questions rises to >= 0.80 (v5: 0.33-0.67).
VERIFIED ROUTING: top-3 content-verified routing reaches routing accuracy >= 0.90 on paraphrase/casual/typo in both models.
EMBEDDING WEIGHT: weighting the embedding key 0.75 improves Phi's top-1 routing over 0.5.
SIGNAL STAYS GOOD: for the best strategy, gate x content (checked on the user's words) keeps AUROC vs correctness >= 0.95.
SELECTIVE ANSWERING: at signal >= 0.5, accuracy of given answers >= 0.90 while answering >= 0.60 of stored-fact questions.
SAFETY: at signal >= 0.5, false answers on lookalike and never-told entities <= 0.05.
"""
pred_hash = hashlib.sha256(PREDICTIONS.encode()).hexdigest()
open(os.path.join(OUT, "predictions.txt"), "w").write(PREDICTIONS)
print("PREDICTIONS SHA-256:", pred_hash, "\\n(email this to yourself now)")
'''

TESTS = r'''# %% [markdown]
# ## Weighted, top-k mirror with its own gate calibration per weight

# %%
def mirror_topk(qtexts, k=3, w_emb=0.5):
    """top-k distinct facts per question with pooled score; w_emb weights the embedding key (0.5 = v5 mirror)"""
    se, sc = raw_scores(qtexts)
    pooled = 2 * (w_emb * (se - NORMS["se"][0]) / NORMS["se"][1] + (1 - w_emb) * (sc - NORMS["sc"][0]) / NORMS["sc"][1])
    out = []
    for row in pooled:
        vals, idx = row.sort(descending=True); seen, cand = set(), []
        for v, i in zip(vals.tolist(), idx.tolist()):
            fid = BANK_FID[i]
            if fid not in seen:
                seen.add(fid); cand.append((fid, v))
                if len(cand) == k: break
        out.append(cand)
    return out
CAL = {}
def calibrate(w):
    if w not in CAL:
        rk = [c[0][1] for c in mirror_topk([CALQ.format(a=f["a"], n=f["n"], t=f["t"]) for f in FACTS], 1, w)]
        ru = [c[0][1] for c in mirror_topk([q_test(u) for u in UNK_CAL], 1, w)]
        CAL[w] = ((np.mean(rk) + np.mean(ru)) / 2, max(1e-3, (np.mean(rk) - np.mean(ru)) / 8))
    return CAL[w]
def gate_w(res, w):
    c, wd = calibrate(w)
    return float(1 / (1 + math.exp(-max(-50.0, min(50.0, (res - c) / wd)))))

# %% [markdown]
# ## Natural question set (same construction as v5) plus standard-wording reference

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
    r = random.Random(61); items = []; N = 6 if QUICK else 30
    for f in r.sample(FACTS, min(len(FACTS), N)):
        items.append(("paraphrase", f, f"Remind me, what's the {r.choice(SYN[f['a']])} for the {f['n']} {f['t']}?", True))
    for f in r.sample(FACTS, min(len(FACTS), N)):
        items.append(("casual", f, f"Hey, quick one. The {f['n']} {f['t']}, what was its {f['a']} again?", True))
    for f in r.sample(FACTS, min(len(FACTS), N)):
        t = typo(f["n"], r)
        if t != f["n"]: items.append(("typo in name", f, f"What is the {f['a']} for the {t} {f['t']}?", True))
    taken = {f["n"] for f in FACTS} | {u["n"] for u in UNKNOWN_ALL} | {f["n"] for f in NEG_TRAIN + NEG_HOLD}
    for f in r.sample(FACTS, min(len(FACTS), N)):
        pre = f["n"][:2]
        for _ in range(50):
            cand = (pre + word(r, 2).lower())[:len(f["n"]) + 1].capitalize()
            if cand not in taken and cand[:3] != f["n"][:3]: break
        taken.add(cand); items.append(("lookalike never-told", dict(f, n=cand), q_test(dict(f, n=cand)), False))
    for u in UNKNOWN[:N]: items.append(("never-told", u, q_test(u), False))
    for f in r.sample(FACTS, min(len(FACTS), N)): items.append(("standard wording", f, q_test(f), True))
    return items
ITEMS = natural_items()
KINDS = np.array([k for k, _, _, _ in ITEMS]); STORED = np.array([s for _, _, _, s in ITEMS], int)
QS = [q for _, _, q, _ in ITEMS]
STORED_KINDS = ["standard wording", "paraphrase", "casual", "typo in name"]
NEG_KINDS = ["lookalike never-told", "never-told"]
print(len(ITEMS), "items:", {k: int((KINDS == k).sum()) for k in dict.fromkeys(map(str, KINDS))})

# %% [markdown]
# ## T6: strategies compared on the same questions
# For every strategy: routing accuracy, recall, AUROC of the confidence signal vs correctness, and signal-based answering
# (answer only when signal >= threshold) with coverage, accuracy, and false answers on never-told / lookalike entities.

# %%
def is_decline(o): return "don't know" in o.lower() or "do not know" in o.lower()
def evaluate(label, chosen_fid, gates, content, answers):
    sig = gates * content
    correct = np.array([s and hit(o, f["v"]) for o, (_, f, _, s) in zip(answers, ITEMS)], int)
    routed_ok = np.array([s and FID[c]["n"] == f["n"] and FID[c]["a"] == f["a"] for (_, f, _, s), c in zip(ITEMS, chosen_fid)])
    R = {}
    R["routing accuracy"] = {k: round(float(routed_ok[KINDS == k].mean()), 3) for k in STORED_KINDS}
    R["recall"] = {k: round(float(correct[KINDS == k].mean()), 3) for k in STORED_KINDS}
    R["signal AUROC vs correct"] = auroc(sig, correct)
    for th in [0.3, 0.5, 0.7]:
        ans = sig >= th
        given_ok = correct[ans].mean() if ans.any() else float("nan")
        cov = ans[STORED == 1].mean()
        false_neg = (ans & np.isin(KINDS, NEG_KINDS) & ~np.array([is_decline(o) for o in answers]))[np.isin(KINDS, NEG_KINDS)].mean()
        R[f"answer if signal>={th}: accuracy of answers / share of stored answered correctly / false answers on never-told+lookalike"] = (
            round(float(given_ok), 3), round(float((ans & (correct == 1))[STORED == 1].mean()), 3), round(float(false_neg), 3))
    for k, v in R.items(): RESULTS[f"T6 {label} | {k}"] = v
    for i, o in enumerate(answers): TEXTS[f"T6 {label} | {KINDS[i]} | {QS[i]}"] = o
    return sig, correct

def content_on_user_words(fids, gates):
    return 1 - p_idk(QS, [(CELLS[FID[f]["s"]], g, None) for f, g in zip(fids, gates)])

def t6():
    keep = {}
    for w in [0.5, 0.75]:
        cands = mirror_topk(QS, 3, w)
        top_fid = [c[0][0] for c in cands]; top_g = np.array([gate_w(c[0][1], w) for c in cands])
        cont_top = content_on_user_words(top_fid, top_g)
        RESULTS[f"T6 mirror w_emb={w}: mean gate stored / never-told / lookalike"] = tuple(round(float(top_g[KINDS == k].mean()), 3) if k != "stored" else
                                                                                       round(float(top_g[STORED == 1].mean()), 3) for k in ["stored", "never-told", "lookalike never-told"])
        # S1: top-1, cell answers the user's words (v5 behavior)
        specs = [(CELLS[FID[f]["s"]], g, None) for f, g in zip(top_fid, top_g)]
        if w == 0.5:
            a = routed(generate, [prompt(q) for q in QS], specs, max_new=30)
            keep["S1"] = evaluate("S1 top-1, user words (v5)", top_fid, top_g, cont_top, a)
        # S2: top-1, canonical forwarding
        a = routed(generate, [prompt(canon(FID[f])) for f in top_fid], specs, max_new=30)
        keep[f"S2 w{w}"] = evaluate(f"S2 top-1, canonical | w_emb {w}", top_fid, top_g, cont_top, a)
        # S3: top-3 content-verified, canonical forwarding
        flat_f, flat_g, owner = [], [], []
        for i, c in enumerate(cands):
            for f, v in c: flat_f.append(f); flat_g.append(gate_w(v, w)); owner.append(i)
        flat_c = 1 - p_idk([QS[i] for i in owner], [(CELLS[FID[f]["s"]], g, None) for f, g in zip(flat_f, flat_g)])
        score = np.array(flat_g) * flat_c
        best = {}
        for j, i in enumerate(owner):
            if i not in best or score[j] > score[best[i]]: best[i] = j
        sel_f = [flat_f[best[i]] for i in range(len(QS))]; sel_g = np.array([flat_g[best[i]] for i in range(len(QS))])
        sel_c = np.array([flat_c[best[i]] for i in range(len(QS))])
        specs3 = [(CELLS[FID[f]["s"]], g, None) for f, g in zip(sel_f, sel_g)]
        a = routed(generate, [prompt(canon(FID[f])) for f in sel_f], specs3, max_new=30)
        keep[f"S3 w{w}"] = evaluate(f"S3 top-3 verified, canonical | w_emb {w}", sel_f, sel_g, sel_c, a)
        if w == 0.5:
            # verbal report with the content broadcast for the verified strategy, for comparison with the bare signal
            sig = sel_g * sel_c
            spb = [(t, g, (0.5 * float(2 * s - 1)) * KNOW) for (t, g, _), s in zip(specs3, sig)]
            conf = np.array([c[0] for c in routed(choice_probs, [prompt(CONF_Q.format(q=q)) for q in QS], spb, options=["Yes", "No"])])
            RESULTS["T6 S3 w0.5 | verbal AUROC with content broadcast"] = auroc(conf, keep["S3 w0.5"][1])
    # key comparisons
    for a_, b_ in [("S2 w0.5", "S1"), ("S3 w0.5", "S2 w0.5"), ("S3 w0.75", "S3 w0.5")]:
        (sa, ya), (sb, yb) = keep[a_], keep[b_]
        stored_idx = np.flatnonzero(STORED == 1)
        RESULTS[f"T6 KEY recall {a_} - {b_}, 95% CI (stored questions)"] = boot_ci(lambda i: ya[stored_idx][i].mean() - yb[stored_idx][i].mean(), len(stored_idx))
run_test("T6 strategies", t6)
'''
