"""
q216d_helix_colab.py — the Q216D double helix on a real language model
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

HOW TO RUN (Google Colab): Runtime > T4 GPU; upload this file; in a cell:  !python q216d_helix_colab.py
About 10-20 minutes. Then download q216d_helix_results.json and attach it in the chat.

NICO'S MODEL (Dec 9): a thruster is 12 densities, each an octave higher. One strand, VOID, runs R1 -> R9 (the signal
comes from the bottom); the other, VECTOR, runs R9 -> R1 (the signal comes from the top). Visibility happens in the
mirror state (R5), through an attractor.

HOW IT IS MAPPED ONTO THE MODEL (my choices; change them if they are not what you mean)
  Thruster    Qwen2.5-0.5B's 24 layers, taken as 12 densities of 2 layers each; density k is one octave deeper.
  VOID        the bottom-up strand: the model's state read upward from the input side.
  VECTOR      the top-down strand: the state read downward from the output side, which is anchored in words.
              Mirror pairing: density k on the VOID strand meets density 13 - k on the VECTOR strand
              (1<->12, 2<->11, ..., 6<->7), so the two strands cross at the centre, as R5 does.
  Reading     each strand's state is read in word space with the model's own final norm and unembedding
              (the 'logit lens'), restricted to the 50 words the model most expects at its output.
  Attractor   the mirror state starts as the product of the two strands' word distributions (both must agree)
              and is pulled for 5 steps toward a single word (m <- m^1.5, renormalised). Its basins are words:
              the word it falls into is what becomes visible in the mirror.

WHAT IS TESTED: can the mirror states show what the model is 'thinking', and warn when its answer is wrong?
  Target      whether the model's arithmetic answer is correct (4,000 few-shot problems "a + b - c").
  Mirror      per mirror pair: disagreement between the strands (Jensen-Shannon), whether the mirror basin is the
              model's final word, and the mirror state's confidence. 6 pairs, 3 features each.
  Controls    the same features from 6 RANDOM layer pairs (40 draws) and from 6 ADJACENT pairs;
              the usual confidence baseline (final-word probability, entropy, top-2 margin).
  Score       AUC of a cross-validated logistic model predicting a correct answer (0.5 = no information).
PASS RULES (fixed before running)
  P1  mirror pairs beat the 95th percentile of random pairs
  P2  baseline + mirror beats the 95th percentile of baseline + random pairs
"""
import json, time, warnings
warnings.filterwarnings("ignore")
import numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

N, K, NRAND, SEED = 4000, 50, 40, 20261209
dev = "cuda" if torch.cuda.is_available() else "cpu"
t0 = time.time()
name = "Qwen/Qwen2.5-0.5B-Instruct"
tok = AutoTokenizer.from_pretrained(name); tok.padding_side = "left"
model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float16 if dev == "cuda" else torch.float32).to(dev).eval()
L = model.config.num_hidden_layers                     # 24
rng = np.random.default_rng(SEED)
probs = [tuple(int(v) for v in r) for r in rng.integers(10, 100, (N, 3))]
FEW = "Compute each.\n12 + 7 - 5 = 14\n40 + 33 - 21 = 52\n25 + 61 - 70 = 16\n"
prompts = [f"{FEW}{a} + {b} - {c} = " for a, b, c in probs]

LP = np.zeros((N, L, K), np.float32)                   # log-probs of the K candidate words at every layer
answers = []
with torch.no_grad():
    for i in range(0, N, 32):
        b = tok(prompts[i:i + 32], return_tensors="pt", padding=True).to(dev)
        out = model(**b, output_hidden_states=True)
        final = out.logits[:, -1].float()
        cand = final.topk(K, dim=-1).indices                       # the words the model most expects
        for l in range(1, L + 1):
            h = model.model.norm(out.hidden_states[l][:, -1])
            lp = torch.log_softmax(model.lm_head(h).float(), -1)
            LP[i:i + len(cand), l - 1] = lp.gather(1, cand).cpu().numpy()
        g = model.generate(**b, max_new_tokens=5, do_sample=False, pad_token_id=tok.eos_token_id)
        answers += tok.batch_decode(g[:, b["input_ids"].shape[1]:], skip_special_tokens=True)

def parse(s):
    s = s.strip().split()[0] if s.strip() else ""
    s = "".join(ch for ch in s if ch.isdigit() or ch == "-")
    try: return int(s)
    except ValueError: return None
y = np.array([parse(s) == a + b_ - c for s, (a, b_, c) in zip(answers, probs)], int)
print(f"model accuracy {y.mean():.3f}; {time.time()-t0:.0f}s", flush=True)

P = np.exp(LP); P /= P.sum(-1, keepdims=True)          # each layer's distribution over the candidate words
FIN = L - 1                                            # final layer index; word 0 of the candidates is the model's output

def pair_features(a, b):
    pa, pb = P[:, a], P[:, b]; m = 0.5 * (pa + pb)
    js = 0.5 * ((pa * (np.log(pa + 1e-12) - np.log(m + 1e-12))).sum(1) + (pb * (np.log(pb + 1e-12) - np.log(m + 1e-12))).sum(1))
    z = pa * pb; z /= z.sum(1, keepdims=True)          # product of the two strands
    for _ in range(5):                                 # attractor: pulled toward one word
        z = z ** 1.5; z /= z.sum(1, keepdims=True)
    basin = z.argmax(1)
    return np.stack([js, (basin == P[:, FIN].argmax(1)).astype(float), z.max(1)], 1)

def feats(pairs): return np.concatenate([pair_features(a, b) for a, b in pairs], 1)
layer = lambda k: 2 * k - 1                            # density k (1..12) -> its upper layer index (0-based)
mirror = [(layer(k), layer(13 - k)) for k in range(1, 7)]
adjacent = [(layer(k), layer(k + 1)) for k in range(1, 12, 2)]
pf = P[:, FIN]; srt = np.sort(pf, 1)
base = np.stack([pf.max(1), -(pf * np.log(pf + 1e-12)).sum(1), srt[:, -1] - srt[:, -2]], 1)

def auc(X):
    m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.5))
    s = cross_val_predict(m, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
    return float(roc_auc_score(y, s))

r = np.random.default_rng(7)
rand_pairs = []
for _ in range(NRAND):
    ls = r.choice(L, 12, replace=False); rand_pairs.append([(int(ls[2 * i]), int(ls[2 * i + 1])) for i in range(6)])
res = dict(model=name, n=N, model_accuracy=float(y.mean()), mirror_pairs=mirror, adjacent_pairs=adjacent)
res["baseline"] = auc(base)
res["mirror"] = auc(feats(mirror)); res["baseline+mirror"] = auc(np.concatenate([base, feats(mirror)], 1))
res["adjacent"] = auc(feats(adjacent)); res["baseline+adjacent"] = auc(np.concatenate([base, feats(adjacent)], 1))
ra = [auc(feats(p)) for p in rand_pairs]; rb = [auc(np.concatenate([base, feats(p)], 1)) for p in rand_pairs]
res["random_pairs_mean"], res["random_pairs_p95"] = float(np.mean(ra)), float(np.percentile(ra, 95))
res["baseline+random_mean"], res["baseline+random_p95"] = float(np.mean(rb)), float(np.percentile(rb, 95))
res["P1"] = res["mirror"] > res["random_pairs_p95"]
res["P2"] = res["baseline+mirror"] > res["baseline+random_p95"]
# what becomes visible where: share of problems whose mirror basin is already the model's final word, per pair
res["visible_per_pair"] = {f"D{k}<->D{13-k}": float(pair_features(a, b)[:, 1].mean()) for k, (a, b) in zip(range(1, 7), mirror)}
res["visible_void_alone"] = {f"D{k}": float((P[:, layer(k)].argmax(1) == P[:, FIN].argmax(1)).mean()) for k in range(1, 13)}
for k, v in res.items():
    if not isinstance(v, (list, dict)): print(k, v)
print("visible per mirror pair:", res["visible_per_pair"])
json.dump(res, open("q216d_helix_results.json", "w"), indent=1, default=str)
print(f"done in {time.time()-t0:.0f}s -> q216d_helix_results.json")
