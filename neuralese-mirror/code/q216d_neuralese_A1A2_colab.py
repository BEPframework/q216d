"""
q216d_neuralese_A1A2_colab.py — Q216D latent memory, Part A, tests A1 and A2
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

Plan: "Q216D Latent Memory - Readable and Sealed Layers (test plan).md", Sections 3-4 and 6.

HOW TO RUN (Google Colab)
  1. Runtime > Change runtime type > T4 GPU.
  2. Upload this file (folder icon on the left), then in a cell:   !python q216d_neuralese_A1A2_colab.py
  3. When it ends (about 10-15 min on a T4; it prints one line per layer and seed), download  q216d_A1A2_results.json  and attach it in the chat.
Needs: torch, transformers, scikit-learn (all preinstalled on Colab). Downloads Qwen2.5-0.5B-Instruct
from Hugging Face (about 1 GB, no account or key needed).

WHAT IT DOES
  Model    Qwen2.5-0.5B-Instruct, frozen. Task: 4,000 arithmetic problems "a + b - c =".
           Hidden state h (896 numbers) of the last prompt token, at a middle and a late layer.
  Targets  (a) is the model's greedy answer correct? (binary)   (b) the first digit of its answer (10 classes)
  Rocket   12 thrusters x 12 densities x 9 dims x 2 poles. Dims 1-4, 6-9 of each pole come from a fixed
           seeded projection of h squashed to (0,1) (a stability-like value). Dim 5 is computed from the
           other eight by the pressure rule of the engine: APP = sum over VOID dims of (x - theta)/8,
           VEP = same over VECTOR dims, theta = 0.22; plus the observer trit (void-obs / vec-obs / mirror,
           thresholds theta5 = 0.20, low = 0.07, the engine's v3 values).
           F (free): VOID and VECTOR projected independently.
           S (strict): VECTOR dim d = 1 - VOID dim (10 - d), the inverse mirror pairing.
           C1 (control): the same projection into 2,592 values, no squashing, no dim-5 rule.
  A1       Ridge decoder from each representation back to h, held-out R^2.
  v2 (Dec 8): few-shot prompt (v1 model accuracy was 3.5%), ridge probes scored by balanced accuracy
           (v1 logistic probes took 24 min per seed and could not beat always-guess-wrong), rare answer digits dropped.
  A2       Linear probes on: the dim-5 slice (288 values), dim-5 + trits, 50 random 288-value slices
           of the other dims, the full Rocket, and raw h. 5-fold cross-validated balanced accuracy.
           Pass rule (fixed before running): dim-5 beats the 95th percentile of the random slices
           on 4 of 5 projection seeds.
"""
import json, time
import numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import warnings; warnings.filterwarnings("ignore")
from sklearn.linear_model import RidgeClassifier, Ridge
from sklearn.model_selection import cross_val_score, train_test_split, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED, N_PROB, N_RAND, SEEDS = 20261208, 4000, 50, [1, 2, 3, 4, 5]
THETA, THETA5, LOW = 0.22, 0.20, 0.07
dev = "cuda" if torch.cuda.is_available() else "cpu"
t0 = time.time()

# ---------------------------------------------------------------- 1. hidden states from the model
name = "Qwen/Qwen2.5-0.5B-Instruct"
tok = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=torch.float16 if dev == "cuda" else torch.float32).to(dev).eval()
L = model.config.num_hidden_layers
LAYERS = {"middle": L // 2, "late": L - 2}

rng = np.random.default_rng(SEED)
probs = [(int(a), int(b), int(c)) for a, b, c in rng.integers(10, 100, (N_PROB, 3))]
FEWSHOT = "Compute each.\n12 + 7 - 5 = 14\n40 + 33 - 21 = 52\n25 + 61 - 70 = 16\n"   # v2: few-shot so the model answers
prompts = [f"{FEWSHOT}{a} + {b} - {c} = " for a, b, c in probs]
H = {k: [] for k in LAYERS}; answers = []
tok.padding_side = "left"
with torch.no_grad():
    for i in range(0, N_PROB, 64):
        batch = tok(prompts[i:i + 64], return_tensors="pt", padding=True).to(dev)
        out = model(**batch, output_hidden_states=True)
        for k, l in LAYERS.items():
            H[k].append(out.hidden_states[l][:, -1, :].float().cpu().numpy())
        gen = model.generate(**batch, max_new_tokens=5, do_sample=False, pad_token_id=tok.eos_token_id)
        answers += tok.batch_decode(gen[:, batch["input_ids"].shape[1]:], skip_special_tokens=True)
H = {k: np.concatenate(v) for k, v in H.items()}

def parse(s):
    s = s.strip().split()[0] if s.strip() else ""
    s = "".join(ch for ch in s if ch.isdigit() or ch == "-")
    try: return int(s)
    except ValueError: return None
pred = [parse(s) for s in answers]
truth = [a + b - c for a, b, c in probs]
y_correct = np.array([p == t for p, t in zip(pred, truth)], int)
first = np.array([int(str(abs(p))[0]) if p is not None else -1 for p in pred])
counts = np.bincount(first[first >= 0], minlength=10)
keep = (first >= 0) & (counts[np.clip(first, 0, 9)] >= 20)   # v2: drop answer digits seen fewer than 20 times
if not 0.1 < y_correct[keep].mean() < 0.9:
    print("NOTE: the model is right on", round(float(y_correct[keep].mean()), 3),
          "of problems; the 'correct' target is lopsided, so read the first-digit target first")
print(f"model accuracy {y_correct.mean():.3f}; parsable answers {keep.mean():.3f}; {time.time()-t0:.0f}s")

# ---------------------------------------------------------------- 2. Rockets
def rocket(h, seed, variant):
    r = np.random.default_rng(seed)
    n, d = h.shape
    hs = (h - h.mean(0)) / (h.std(0) + 1e-6)
    if variant == "C1":
        return hs @ (r.standard_normal((d, 2592)) / np.sqrt(d)), None
    P = r.standard_normal((d, 12 * 12 * 8 * 2)) / np.sqrt(d)
    x = 1 / (1 + np.exp(-(hs @ P)))                     # stability-like values in (0, 1)
    x = x.reshape(n, 12, 12, 2, 8)                       # pole 0 = VOID, 1 = VECTOR; 8 non-mirror dims
    if variant == "S":                                   # VECTOR dim d = 1 - VOID dim (10 - d)
        x[:, :, :, 1, :] = 1 - x[:, :, :, 0, ::-1]
    app = ((x[:, :, :, 0, :] - THETA) / 8).sum(-1)       # (n, 12, 12)
    vep = ((x[:, :, :, 1, :] - THETA) / 8).sum(-1)
    dim5 = np.stack([app, vep], -1).reshape(n, 288)
    trit = np.where((app > THETA5) & (vep < THETA5), 0, np.where((vep > THETA5) & (app < THETA5), 1,
                    np.where((app < LOW) & (vep < LOW), 2, 3))).reshape(n, 144)
    trit_oh = np.eye(4)[trit].reshape(n, 576)
    others = x.reshape(n, 2304)
    full = np.concatenate([others, dim5], 1)
    return full, dict(dim5=dim5, dim5_trit=np.concatenate([dim5, trit_oh], 1), others=others)

def r2(X, Y):
    Xa, Xb, Ya, Yb = train_test_split(X, Y, test_size=0.25, random_state=0)
    m = make_pipeline(StandardScaler(), Ridge(alpha=1.0)).fit(Xa, Ya)
    res = ((Yb - m.predict(Xb)) ** 2).sum(); tot = ((Yb - Ya.mean(0)) ** 2).sum()
    return float(1 - res / tot)

def acc(X, y):
    # v2: closed-form ridge probe (about 50x faster than logistic on CPU) and balanced accuracy,
    # so a probe that always guesses the most common answer scores 1/(number of classes), not 96%
    m = make_pipeline(StandardScaler(), RidgeClassifier(alpha=10.0))
    return float(cross_val_score(m, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0),
                                 scoring="balanced_accuracy").mean())

# ---------------------------------------------------------------- 3. A1 and A2
results = dict(model=name, layers=LAYERS, n=N_PROB, model_accuracy=float(y_correct.mean()), A1={}, A2={})
for lname, h in H.items():
    hk = h[keep]; tasks = {"correct": y_correct[keep], "first_digit": first[keep]}
    results["A1"][lname] = {}; results["A2"][lname] = {}
    for s in SEEDS:
        a1 = {v: r2(rocket(hk, s, v)[0], hk) for v in ("F", "S", "C1")}
        results["A1"][lname][s] = a1
        full, parts = rocket(hk, s, "F")
        rs = np.random.default_rng(1000 + s)
        a2 = {}
        for tname, y in tasks.items():
            rand = [acc(parts["others"][:, rs.choice(2304, 288, replace=False)], y) for _ in range(N_RAND)]
            a2[tname] = dict(dim5=acc(parts["dim5"], y), dim5_trit=acc(parts["dim5_trit"], y),
                             random_p95=float(np.percentile(rand, 95)), random_mean=float(np.mean(rand)),
                             full_rocket=acc(full, y), raw_h=acc(hk, y),
                             chance=float(1 / len(np.unique(y))))
            a2[tname]["dim5_passes"] = a2[tname]["dim5"] > a2[tname]["random_p95"]
        results["A2"][lname][s] = a2
        print(f"[{lname} seed {s}] A1 R2 {a1}  A2 correct: dim5 {a2['correct']['dim5']:.3f} vs p95 {a2['correct']['random_p95']:.3f}"
              f"  first digit: dim5 {a2['first_digit']['dim5']:.3f} vs p95 {a2['first_digit']['random_p95']:.3f}  ({time.time()-t0:.0f}s)")
    for tname in ("correct", "first_digit"):
        n_pass = sum(results["A2"][lname][s][tname]["dim5_passes"] for s in SEEDS)
        results["A2"][lname][f"{tname}_verdict"] = f"dim-5 beat p95 on {n_pass} of 5 seeds: {'PASS' if n_pass >= 4 else 'FAIL'}"
        print(lname, tname, results["A2"][lname][f"{tname}_verdict"])

json.dump(results, open("q216d_A1A2_results.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(f"done in {time.time()-t0:.0f}s -> q216d_A1A2_results.json")
