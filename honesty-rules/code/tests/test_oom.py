import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE)
exec(open(os.path.join(HERE, "tiny_model.py")).read())
import os, importlib, torch, shutil
shutil.rmtree(os.path.abspath("fact_save"), ignore_errors=True); os.makedirs(os.path.abspath("fact_save"))
os.environ.update(Q216D_ZS_BATCH="8", Q216D_ZS_VERSIONS="neutral,wrong", Q216D_ZS_S2A="0", Q216D_BASE_PARTS="zeroshot", Q216D_ZS_MAXNEW="30")
os.environ["Q216D_MODEL"] = "allenai/OLMo-2-1124-7B-Instruct"
Fm = importlib.import_module("q216d_llm_factorial_colab"); Fm.load = load; Fm.SEEDS = [2]; Fm.H.STEPS = 5
T = importlib.import_module("q216d_llm_baselines_colab")
ZERO_SHOT = [False]; _run = T.run_zeroshot        # only the zero-shot stage pretends to run out of memory
def run_zs(*a):
    ZERO_SHOT[0] = True
    try: return _run(*a)
    finally: ZERO_SHOT[0] = False
T.run_zeroshot = run_zs
def load_oom(seed):
    tok, m = load(seed); orig = m.generate
    def gen(**kw):
        if ZERO_SHOT[0] and kw["input_ids"].shape[0] > 2: raise torch.cuda.OutOfMemoryError("fake")
        return orig(**kw)
    m.generate = gen; return tok, m
T.load = load_oom; T.SEEDS = [2]; Fm.load = load; T.main()
import json; s = json.load(open("q216d_llm_baselines_results.json"))["results"]["2"]; print(sorted(s["accuracy"]))
print("DONE")
