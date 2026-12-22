"""Offline check of q216d_llm_hard_colab.py: a tiny random Qwen2 and a character tokenizer (no download)."""
import sys, types, torch
sys.argv = ["x", "--tiny"]
import os; HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE); sys.path.insert(0, CODE)
import q216d_llm_hard_colab as M
from transformers import Qwen2Config, Qwen2ForCausalLM
from peft import LoraConfig, get_peft_model

class Enc(dict):
    def __getattr__(self, k): return self[k]
    def to(self, d): return Enc({k: v.to(d) for k, v in self.items()})
class CharTok:
    chars = list("0123456789+-=?:().,! \nabcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    def __init__(self):
        self.v = {c: i + 2 for i, c in enumerate(self.chars)}; self.inv = {i: c for c, i in self.v.items()}
        self.pad_token_id, self.eos_token_id, self.pad_token, self.padding_side = 0, 1, "<pad>", "right"
    def __call__(self, txt, add_special_tokens=False, return_tensors=None, padding=False):
        if isinstance(txt, str): return Enc(input_ids=[self.v[c] for c in txt])
        seqs = [[self.v[c] for c in t] for t in txt]; L = max(map(len, seqs))
        ids = torch.zeros(len(seqs), L, dtype=torch.long); am = torch.zeros(len(seqs), L, dtype=torch.long)
        for k, s in enumerate(seqs):
            if self.padding_side == "left": ids[k, L - len(s):] = torch.tensor(s); am[k, L - len(s):] = 1
            else: ids[k, :len(s)] = torch.tensor(s); am[k, :len(s)] = 1
        return Enc(input_ids=ids, attention_mask=am)
    def batch_decode(self, g, skip_special_tokens=True):
        return ["".join(self.inv.get(int(i), "") for i in row) for row in g]

def load(seed):
    torch.manual_seed(seed)
    tok = CharTok()
    cfg = Qwen2Config(vocab_size=96, hidden_size=64, intermediate_size=128, num_hidden_layers=2, num_attention_heads=4,
                      num_key_value_heads=2, max_position_embeddings=256, pad_token_id=0, eos_token_id=1, bos_token_id=1)
    base = Qwen2ForCausalLM(cfg)
    lc = LoraConfig(r=4, lora_alpha=8, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], lora_dropout=0.0, task_type="CAUSAL_LM")
    return tok, get_peft_model(base, lc)

import os, json, shutil, io
os.environ["Q216D_SAVE_DIR"] = os.path.abspath("fact_save"); shutil.rmtree(os.path.abspath("fact_save"), ignore_errors=True); os.makedirs(os.path.abspath("fact_save"))
import importlib
M.SAVE_DIR = os.path.abspath("fact_save")
Fm = importlib.import_module("q216d_llm_factorial_colab"); Fm.load = load; Fm.SEEDS = [1]; Fm.main()
r = json.load(open("q216d_llm_factorial_results.json")); print("factorial seed 1 rule:", r["rule"], "seeds", r["seeds"])
assert list(r["results"]) == ["1"] and r["results"]["1"]["exploratory_teacher_shown"] == {}
import csv; ms = {x["method"] for x in csv.DictReader(open("q216d_factorial_rows.csv"))}; print(sorted(ms)); assert not any("shown" in m for m in ms)
T = importlib.import_module("q216d_llm_faith2x2_colab"); T.load = load; T.SEEDS = [1]; T.main()
print(sorted(os.listdir(os.path.abspath("fact_save"))))
assert "q216d_llm_faith2x2_results_seeds_1.json" in os.listdir(os.path.abspath("fact_save"))
print("DONE")
