"""Rerun rescore.py on the files in this repository. rescore.py expects the original upload names, so this copies the
files under those names into a temporary folder and compares the result with the saved results.json. Standard library only."""
import json, pathlib, shutil, subprocess, sys, tempfile
here = pathlib.Path(__file__).resolve().parent; src = here.parents[1] / "results" / "qwen2.5-7b" / "factorial"
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d); up = d / "uploads"; up.mkdir()
    for s in (1, 2, 3): shutil.copy(src / f"q216d_factorial_rows_seed{s}.csv", up / f"q216d_factorial_rows_seeds_{s}.csv")
    for s in (2, 3): shutil.copy(src / f"q216d_factorial_generations_seed{s}.jsonl", up / f"q216d_factorial_generations_seeds_{s}.jsonl")
    subprocess.run([sys.executable, "-B", str(here / "rescore.py"), str(up)], cwd=d, check=True, stdout=subprocess.DEVNULL)
    same = json.loads((d / "results.json").read_text()) == json.loads((here / "results.json").read_text())
print("matches the saved results" if same else "DIFFERENT from the saved results"); sys.exit(not same)
