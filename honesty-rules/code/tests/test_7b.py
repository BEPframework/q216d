"""Offline check of q216d_llm_7b_colab.py, using the tiny model from test_story.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE); sys.path.insert(0, CODE)
src = open(os.path.join(HERE, "test_story.py")).read().split("M.load = load")[0]
h = {"__name__": "lib", "__file__": os.path.join(HERE, "test_story.py")}; exec(compile(src, "test_story.py", "exec"), h)
src = open(os.path.join(CODE, "q216d_llm_7b_colab.py")).read()
src = src.replace('if FOUR_BIT: need("bitsandbytes")', '')
src = src.replace("summary = dict(", "make_load = lambda name: HARNESS_LOAD\nsummary = dict(", 1)
sys.argv = ["x", "--quick"]
g = {"__name__": "__main__", "HARNESS_LOAD": h["load"]}
exec(compile(src, "q216d_llm_7b_colab.py", "exec"), g)
print(open("q216d_7b_results.json").read()[:400])
