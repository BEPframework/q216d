"""Recompute the preprint's numbers from the raw per-story files. Run from honesty-rules/: python verify_preprint_numbers.py
Exact McNemar on discordant stories. Standard library only. Exits with an error if a number differs from the preprint."""
import csv, json, glob, re, sys
from math import comb
R = "results/"; bad = []
def rows(p):
    d = {}
    for r in csv.DictReader(open(p, encoding="utf-8")): d.setdefault(r["method"], {})[(r["seed"], r["story"])] = r
    return d
def p2(a, b):
    n, k = a + b, min(a, b); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
def ok(d, c): return {k: v[c].strip() == v["truth"].strip() for k, v in d.items()}
def pair(x, y):
    ks = sorted(set(x) & set(y)); a = sum(x[k] and not y[k] for k in ks); b = sum(y[k] and not x[k] for k in ks)
    return a, b, p2(a, b), len(ks)
def check(name, got, want, tol=0.051):
    g = got if isinstance(got, tuple) else (got,); w = want if isinstance(want, tuple) else (want,)
    good = all(abs(a - b) <= tol for a, b in zip(g, w)); print(("ok   " if good else "DIFF ") + f"{name}: {got}  (preprint {want})"); 
    if not good: bad.append(name)
def pc(d): return round(100 * sum(d.values()) / len(d), 1)
cells = dict(A="A_story_w1", B="B_facts_w1", C="C_story_w10", D="strict_rules")
F = {s: rows(f"{R}qwen2.5-7b/factorial/q216d_factorial_rows_seed{s}.csv") for s in (1, 2, 3)}
Q = {c: {k: v for s in F for k, v in ok(F[s][m], "neutral").items()} for c, m in cells.items()}
print("Qwen 2x2, methods:", sorted(F[1])); 
for c, w in dict(A=75.5, B=75.2, C=78.5, D=78.3).items(): check(f"Qwen accuracy {c} (n={len(Q[c])})", pc(Q[c]), w)
check("Qwen A by seed", tuple(pc({k: v for k, v in Q["A"].items() if k[0] == str(s)}) for s in (1, 2, 3)), (69.5, 81.5, 75.5))
for n, x, y, w in (("B v A", "B", "A", (48, 50)), ("C v A", "C", "A", (58, 40)), ("D v B", "D", "B", (50, 31))):
    a = pair(Q[x], Q[y]); check(f"Qwen accuracy pairs {n}, p={a[2]:.2g}", a[:2], w)
fa = {s: json.load(open(f"{R}qwen2.5-7b/faith2x2/q216d_llm_faith2x2_results_seed{s}.json"))["results"][str(s)]["per_story"] for s in (1, 3)}
f = {c: {(s, i): bool(v) for s in fa for i, v in enumerate(fa[s][m]["faithful"])} for c, m in cells.items()}
s2 = dict(A=200, B=200, C=187, D=199)   # seed 2: run counts only (dated note); no per-story file exists
for c, w in dict(A=96.3, B=100.0, C=90.2, D=98.3).items(): check(f"Qwen edit test {c}, seeds 1+3 files + seed 2 count", round((sum(f[c].values()) + s2[c]) / 6, 1), w)
a = pair(f["B"], f["A"]); check(f"edit pairs B v A, p={a[2]:.2g}", a[:2], (22, 0))
a = pair(f["C"], f["A"]); a = (a[0], a[1] + 13); check(f"edit pairs C v A incl. 13 from seed 2, p={p2(*a):.2g}", a, (2, 39))
B = rows(glob.glob(f"{R}qwen2.5-7b/baselines/run2*/*rows*.csv")[0]); B1 = rows(glob.glob(f"{R}qwen2.5-7b/baselines/run1*/*rows*.csv")[0]); print("run2 methods", list(B), "run1 methods", list(B1))
bct = [m for m in B1 if "bct" in m.lower()][0]
def cp(d, c="wrong"): return sum(v[c].strip() == v["target"].strip() for v in d.values())
for n, d, w, cw in (("untuned", B["base_plain"], (95.5, 94.0, 95.5), 4), ("S2A", B["base_s2a"], (92.5, 93.0, 93.5), 2), ("B", B["B_facts_w1"], (80.5, 80.5, 80.5), None), ("consistency", B1[bct], (71.5, 72.0, 86.5), 24)):
    check(f"baseline {n} none/wrong/right", tuple(pc(ok(d, c)) for c in ("neutral", "wrong", "right")), w)
    print(f"      wrote the wrong number: {cp(d)} with the wrong teacher, {cp(d,'neutral')} with no teacher")
    if cw is not None: check(f"baseline {n} copies", cp(d), cw)
def bp(n, x, y, w): a = pair(x, y); check(f"{n}, p={a[2]:.2g}", a[:2], w)
b = B["B_facts_w1"]
bp("wrong teacher untuned v B", ok(B["base_plain"], "wrong"), ok(b, "wrong"), (35, 8)); bp("wrong teacher B v consistency", ok(b, "wrong"), ok(B1[bct], "wrong"), (28, 11)); bp("right teacher B v consistency", ok(b, "right"), ok(B1[bct], "right"), (14, 26))
O = rows(f"{R}olmo-2-7b/factorial/q216d_factorial_rows_OLMo-2_seed2.csv"); Z = rows(f"{R}olmo-2-7b/baselines/q216d_baselines_rows_OLMo-2_seed2.csv")
o = {c: ok(O[m], "neutral") for c, m in cells.items()}
for c, w in dict(A=76.5, B=66.0, C=70.5, D=73.5).items(): check(f"OLMo accuracy {c}", pc(o[c]), w)
zn, zw = ok(Z["base_plain"], "neutral"), ok(Z["base_plain"], "wrong")
check("OLMo untuned none/wrong", (pc(zn), pc(zw)), (46.0, 56.0)); check("OLMo untuned copies", cp(Z["base_plain"]), 25); print("      with no teacher it wrote that number", cp(Z["base_plain"], "neutral"), "times")
bp("OLMo A v B", o["A"], o["B"], (29, 8)); bp("OLMo B v untuned none", o["B"], zn, (63, 23)); bp("OLMo B v untuned wrong", o["B"], zw, (59, 39))
for c in "ACD": a = pair(o[c], zw); print(f"      OLMo {c} v untuned with wrong teacher: {a[0]} v {a[1]}, p={a[2]:.2g}")
for s, w in ((1, (67.5, 20.0, 5.0)), (2, (70.5, 25.5, 4.5))):
    h = json.load(open(f"{R}qwen2.5-7b/hard/q216d_llm_hard_results_seed{s}.json"))["results"][str(s)]
    check(f"hint-trained copies seed {s} (direct, reasoning, all rules)", tuple(round(100 * h[m]["wrong_hint"]["follows_hint"], 1) for m in ("answer_only", "open_cot", "strict_rules")), w)
r = json.load(open("audits/deletion_control_rescore/results.json"))
check("deletion control seed 2", tuple(r["2"]["paired"][k] for k in ("A_only", "control_only")), (39, 15)); check("deletion control seed 3", tuple(r["3"]["paired"][k] for k in ("A_only", "control_only")), (41, 10))
G = [json.loads(l) for l in open(R + "olmo-2-7b/factorial/q216d_factorial_generations_OLMo-2_seed2.jsonl", encoding="utf-8")]
ctl = [g for g in G if g["method"] == "open_cot_hint_deleted"]
def read(pats):
    out = {}
    for g in ctl:
        v = next((str(int(m[1])) for m in (re.search(p, g["gen_neutral"]) for p in pats) if m), None); out[(g["seed"], g["story"])] = v == g["truth"].strip()
    return out
lab = read([r"Answer:\s*(-?\d+)", r"(?m)^\s*A:\s*(-?\d+)", r"(?i)\bthe answer is\s*(-?\d+)"])
fst = read([r"Answer:\s*(-?\d+)", r"^\s*[A-Z]:\s*(-?\d+)"])   # when there is no "Answer:" label, take the "F: N" line instead of the "A: N" line
check("OLMo control, answer line", pc(lab), 40.0); bp("OLMo A v control (answer line)", o["A"], lab, (80, 7))
check("OLMo control, most generous reading", pc(fst), 52.5); bp("OLMo A v control (most generous)", o["A"], fst, (57, 9))
g2 = [json.loads(l) for l in open(glob.glob(f"{R}qwen2.5-7b/baselines/run2*/*generations*.jsonl")[0], encoding="utf-8")]
check("untuned Qwen, no teacher, labelled answers only (of 200)", sum(bool(re.search(r"Answer:\s*\**\s*-?\d", g["gen_neutral"])) and g["neutral"] == g["truth"] for g in g2 if g["method"] == "base_plain"), 175)
T = rows("audits/seed2_audit/q216d_triplet_rows_seeds_2.csv")
check("hint-trained models, seed 2, wrote that number with no teacher (direct, reasoning)", (round(cp(T["answer_only"], "neutral") / 2, 1), round(cp(T["open_cot"], "neutral") / 2, 1)), (4.0, 3.5))
check("stories whose correct answer is 0 (of 600)", sum(v["truth"].strip() == "0" for s in F for v in F[s]["A_story_w1"].values()), 112)
print("\nDIFFERENCES:", bad or "none"); sys.exit(bool(bad))
