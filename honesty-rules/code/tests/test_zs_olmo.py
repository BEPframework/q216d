import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE)
exec(open(os.path.join(HERE, "tiny_model.py")).read())
import os, json, importlib, csv
M.SAVE_DIR = os.path.abspath("fact_save"); os.makedirs(M.SAVE_DIR, exist_ok=True)
os.environ.update(Q216D_ZS_BATCH="8", Q216D_ZS_VERSIONS="neutral,wrong", Q216D_ZS_S2A="0", Q216D_BASE_PARTS="zeroshot", Q216D_ZS_MAXNEW="40")
os.environ["Q216D_MODEL"] = "allenai/OLMo-2-1124-7B-Instruct"
Fm = importlib.import_module("q216d_llm_factorial_colab"); Fm.load = load; Fm.SEEDS = [2]
H = Fm.H; H.STEPS = 5
T = importlib.import_module("q216d_llm_baselines_colab"); T.load = load; T.SEEDS = [2]; T.main()
r = json.load(open("q216d_llm_baselines_results.json")); s = r["results"]["2"]
print("methods", sorted(s["accuracy"])); print(s["accuracy"]["base_plain"]); print("questions", list(s["questions"]))
rows = list(csv.DictReader(open("q216d_baselines_rows.csv")))
print({x["right"] for x in rows if x["method"]=="base_plain"})
print(sorted(os.listdir(os.path.abspath("fact_save"))))
T2 = importlib.reload(T); T2.load = load; T2.SEEDS=[2]; T2.main()   # resume: should load from partial
print("DONE")
