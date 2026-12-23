"""
q216d_mirror_v3_colab.py — Q216D latent memory, A2 v3: the mirror read as up and down
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

Follows "Q216D Latent Memory - Part A Results (A1, A2).md".

HOW TO RUN (Google Colab)
  1. Runtime > Change runtime type > T4 GPU.
  2. Upload this file, then in a cell:   !python q216d_mirror_v3_colab.py
  3. When it prints "done" (about 35-50 min; one line per seed and target), download  q216d_mirror_v3_results.json  and attach it in the chat.

THE IDEA (Nico, Dec 8)
  VOID-R5 and VECTOR-R5 are up and down: one view is normal, one is inverted. As with the eye, the
  inverted view is flipped back and the meaning is where the two views DISAGREE, not in either total.

WHY TWO LAYERS
  In v2 both poles came from one random projection of one hidden state, so the VOID/VECTOR labels were
  arbitrary and no pairing could be special. Here the two poles are two real views of the same thought:
    VOID   = the middle layer (12) through a fixed seeded projection P, squashed to (0, 1)
    VECTOR = the late layer (22) through the SAME P, stored inverted (v -> 1 - v) and mirrored (d -> 10 - d)
  So the mirror pairing lines each VOID value up with the VECTOR value of the same projection.

READOUTS (all from one Rocket: 12 thrusters x 12 densities x 8 dims x 2 poles)
  mirror      flip VECTOR back (un-mirror, un-invert) and take VOID minus it: 1,152 disparity values
  mirror_trit each disparity as a state: void-high / vector-high / agree (|d| <= 0.07, the engine's
              return-to-mirror value), one-hot, 3,456 values
  sums        the v2 pressure rule: per density APP and VEP sums, 288 values
  sums_trit   sums plus the v2 observer trit (theta5 0.20, low 0.07), 864 values

CONTROLS (fixed before running)
  mispaired   the same disparity, but each VOID value paired with a random VECTOR value (20 draws)
  slices      random slices of the 2,304 Rocket values, same size as the readout (40 draws)
  grouped     the sums rule on random groups of 8 values instead of densities and poles (20 draws)

PASS RULES (each on at least 4 of 5 projection seeds, per target)
  P1 mirror beats the 95th percentile of BOTH mispaired and slices
  P2 mirror_trit beats the 95th percentile of mispaired (trit form)
  P3 sums_trit beats the 95th percentile of BOTH grouped (sums + trit) and slices of 864
Targets: is the model's answer correct; the first digit of its answer. Probes: ridge classifiers, 5-fold
balanced accuracy. References: each view alone, both views, raw hidden states.
"""
import json, time, warnings
warnings.filterwarnings("ignore")
import numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from sklearn.linear_model import RidgeClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED, N_PROB, SEEDS = 20261208, 4000, [1, 2, 3, 4, 5]
N_MIS, N_SLICE, N_GROUP = 20, 40, 20
THETA, THETA5, LOW, AGREE = 0.22, 0.20, 0.07, 0.07
dev = "cuda" if torch.cuda.is_available() else "cpu"
t0 = time.time()

# ---------------------------------------------------------------- 1. hidden states (same as v2)
name = "Qwen/Qwen2.5-0.5B-Instruct"
tok = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float16 if dev == "cuda" else torch.float32).to(dev).eval()
L = model.config.num_hidden_layers
LAYERS = {"middle": L // 2, "late": L - 2}
rng = np.random.default_rng(SEED)
probs = [(int(a), int(b), int(c)) for a, b, c in rng.integers(10, 100, (N_PROB, 3))]
FEWSHOT = "Compute each.\n12 + 7 - 5 = 14\n40 + 33 - 21 = 52\n25 + 61 - 70 = 16\n"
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
keep = (first >= 0) & (counts[np.clip(first, 0, 9)] >= 20)
hm, hl = H["middle"][keep], H["late"][keep]
tasks = {"correct": y_correct[keep], "first_digit": first[keep]}
n = len(hm)
print(f"model accuracy {y_correct.mean():.3f}; kept {n}; {time.time()-t0:.0f}s", flush=True)

# ---------------------------------------------------------------- 2. the two-view Rocket and its readouts
def squash(h, P):
    hs = (h - h.mean(0)) / (h.std(0) + 1e-6)
    return 1 / (1 + np.exp(-(hs @ P)))

def rocket(seed):
    P = np.random.default_rng(seed).standard_normal((hm.shape[1], 1152)) / np.sqrt(hm.shape[1])
    void = squash(hm, P).reshape(n, 12, 12, 8)                   # normal view
    vector = (1 - squash(hl, P).reshape(n, 12, 12, 8))[..., ::-1]  # inverted (1 - v) and mirrored (d -> 10 - d)
    return void, vector

def disparity(void, vector, perm=None):
    back = (1 - vector[..., ::-1]).reshape(n, 1152)              # flip the inverted view back
    if perm is not None: back = back[:, perm]                    # control: pair with the wrong values
    d = void.reshape(n, 1152) - back
    state = np.where(d > AGREE, 0, np.where(d < -AGREE, 1, 2))   # void-high / vector-high / agree
    return d, np.eye(3, dtype=np.float32)[state].reshape(n, 3456)

def sums_rule(app, vep):
    trit = np.where((app > THETA5) & (vep < THETA5), 0, np.where((vep > THETA5) & (app < THETA5), 1,
                    np.where((app < LOW) & (vep < LOW), 2, 3)))
    s = np.concatenate([app, vep], 1)
    return s, np.concatenate([s, np.eye(4, dtype=np.float32)[trit].reshape(n, -1)], 1)

def acc(X, y):
    m = make_pipeline(StandardScaler(), RidgeClassifier(alpha=10.0))
    return float(cross_val_score(m, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0),
                                 scoring="balanced_accuracy").mean())

p95 = lambda v: float(np.percentile(v, 95))

# ---------------------------------------------------------------- 3. probes
results = dict(model=name, layers=LAYERS, n=n, model_accuracy=float(y_correct.mean()), runs={})
refs_raw = {t: dict(raw_middle=acc(hm, y), raw_late=acc(hl, y), raw_both=acc(np.concatenate([hm, hl], 1), y))
            for t, y in tasks.items()}
for s in SEEDS:
    void, vector = rocket(s)
    allv = np.concatenate([void.reshape(n, 1152), vector.reshape(n, 1152)], 1)
    mir, mir_t = disparity(void, vector)
    app = ((void - THETA) / 8).sum(-1).reshape(n, 144); vep = ((vector - THETA) / 8).sum(-1).reshape(n, 144)
    sums, sums_t = sums_rule(app, vep)
    r = np.random.default_rng(1000 + s)
    perms = [r.permutation(1152) for _ in range(N_MIS)]
    groups = [r.permutation(2304) for _ in range(N_GROUP)]
    out = {}
    for t, y in tasks.items():
        o = dict(chance=float(1 / len(np.unique(y))),
                 mirror=acc(mir, y), mirror_trit=acc(mir_t, y), sums=acc(sums, y), sums_trit=acc(sums_t, y),
                 void_view=acc(void.reshape(n, -1), y), vector_view=acc(vector.reshape(n, -1), y), both_views=acc(allv, y),
                 **refs_raw[t])
        mis = [disparity(void, vector, p) for p in perms]
        o["mispaired_p95"] = p95([acc(a, y) for a, _ in mis])
        o["mispaired_trit_p95"] = p95([acc(b, y) for _, b in mis])
        o["slice1152_p95"] = p95([acc(allv[:, r.choice(2304, 1152, replace=False)], y) for _ in range(N_SLICE)])
        o["slice864_p95"] = p95([acc(allv[:, r.choice(2304, 864, replace=False)], y) for _ in range(N_SLICE)])
        g = []
        for perm in groups:
            ps = ((allv[:, perm].reshape(n, 288, 8) - THETA) / 8).sum(-1)
            g.append(acc(sums_rule(ps[:, :144], ps[:, 144:])[1], y))
        o["grouped_trit_p95"] = p95(g)
        o["P1"] = o["mirror"] > o["mispaired_p95"] and o["mirror"] > o["slice1152_p95"]
        o["P2"] = o["mirror_trit"] > o["mispaired_trit_p95"]
        o["P3"] = o["sums_trit"] > o["grouped_trit_p95"] and o["sums_trit"] > o["slice864_p95"]
        out[t] = o
        print(f"[seed {s}] {t:11} mirror {o['mirror']:.3f} (mispaired p95 {o['mispaired_p95']:.3f}, slices p95 {o['slice1152_p95']:.3f})"
              f" | mirror_trit {o['mirror_trit']:.3f} (mispaired p95 {o['mispaired_trit_p95']:.3f})"
              f" | sums_trit {o['sums_trit']:.3f} (grouped p95 {o['grouped_trit_p95']:.3f}, slices p95 {o['slice864_p95']:.3f})"
              f" | both views {o['both_views']:.3f}  ({time.time()-t0:.0f}s)", flush=True)
    results["runs"][s] = out

for t in tasks:
    for rule in ("P1", "P2", "P3"):
        k = sum(results["runs"][s][t][rule] for s in SEEDS)
        results[f"{t}_{rule}"] = f"{k} of 5 seeds: {'PASS' if k >= 4 else 'FAIL'}"
        print(t, rule, results[f"{t}_{rule}"])

json.dump(results, open("q216d_mirror_v3_results.json", "w"), indent=1,
          default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(f"done in {time.time()-t0:.0f}s -> q216d_mirror_v3_results.json")
