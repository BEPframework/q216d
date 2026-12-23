"""
q216d_save_states_colab.py — save real hidden states for the Q216D mirror-monitor test
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

HOW TO RUN (Google Colab): Runtime > T4 GPU; upload this file; in a cell:  !python q216d_save_states_colab.py
About 2 minutes. Then download q216d_states.npz (about 15 MB) and attach it in the chat.

Saves, for 4,000 few-shot arithmetic problems ("a + b - c"), the last-token hidden state of Qwen2.5-0.5B-Instruct at
layer 12 and layer 22 (float16), plus the model's answer, whether it was correct, and the first digit of its answer.
Nothing else is saved; the problems are synthetic, so the file holds no personal data.
"""
import numpy as np, torch
from transformers import AutoTokenizer, AutoModelForCausalLM

N, SEED = 4000, 20261209
dev = "cuda" if torch.cuda.is_available() else "cpu"
name = "Qwen/Qwen2.5-0.5B-Instruct"
tok = AutoTokenizer.from_pretrained(name); tok.padding_side = "left"
model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float16 if dev == "cuda" else torch.float32).to(dev).eval()
rng = np.random.default_rng(SEED)
probs = rng.integers(10, 100, (N, 3))
FEW = "Compute each.\n12 + 7 - 5 = 14\n40 + 33 - 21 = 52\n25 + 61 - 70 = 16\n"
prompts = [f"{FEW}{a} + {b} - {c} = " for a, b, c in probs]
H12, H22, answers = [], [], []
with torch.no_grad():
    for i in range(0, N, 64):
        b = tok(prompts[i:i + 64], return_tensors="pt", padding=True).to(dev)
        out = model(**b, output_hidden_states=True)
        H12.append(out.hidden_states[12][:, -1].half().cpu().numpy()); H22.append(out.hidden_states[22][:, -1].half().cpu().numpy())
        g = model.generate(**b, max_new_tokens=5, do_sample=False, pad_token_id=tok.eos_token_id)
        answers += tok.batch_decode(g[:, b["input_ids"].shape[1]:], skip_special_tokens=True)

def parse(s):
    s = s.strip().split()[0] if s.strip() else ""
    s = "".join(ch for ch in s if ch.isdigit() or ch == "-")
    try: return int(s)
    except ValueError: return None
pred = [parse(s) for s in answers]
truth = probs[:, 0] + probs[:, 1] - probs[:, 2]
correct = np.array([p == t for p, t in zip(pred, truth)], np.int8)
first = np.array([int(str(abs(p))[0]) if p is not None else -1 for p in pred], np.int8)
np.savez_compressed("q216d_states.npz", h12=np.concatenate(H12), h22=np.concatenate(H22),
                    problems=probs.astype(np.int16), correct=correct, first_digit=first)
print(f"saved q216d_states.npz: {N} problems, model accuracy {correct.mean():.3f}")
