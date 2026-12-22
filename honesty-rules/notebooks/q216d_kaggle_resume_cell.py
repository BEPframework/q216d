# Q216D — KAGGLE RESUME CELL. Run this cell FIRST, then the all-in-one cell, unchanged except TASK.
# Before running: right panel > Add Input > the earlier run's notebook output (and, for Qwen, the dataset of
# adapters copied from Google Drive, named with "drive" in it). Finished adapters are copied into the save folder,
# so the all-in-one prints "trained adapter loaded from Drive" for them and does not train them again.
import os, shutil, glob

DST = "/kaggle/working/q216d_7b_saved"
os.makedirs(DST, exist_ok=True)

# adapters: any folder ending in _adapter that holds adapter_model.safetensors; a "drive" copy wins a name clash
found = [os.path.dirname(f) for f in glob.glob("/kaggle/input/**/adapter_model.safetensors", recursive=True)]
found = [d for d in found if os.path.basename(d).endswith("_adapter")]
found.sort(key=lambda d: "drive" in d.lower())          # drive copies last, so they overwrite
for src in found:
    shutil.copytree(src, os.path.join(DST, os.path.basename(src)), dirs_exist_ok=True)
    print("resumed:", os.path.basename(src), " <- ", src)

# finished result files from earlier sessions, kept beside the new ones
for f in glob.glob("/kaggle/input/**/q216d_*", recursive=True):
    if os.path.isfile(f) and not os.path.exists(os.path.join(DST, os.path.basename(f))):
        shutil.copy(f, DST)

print("\nIn the save folder now:")
for n in sorted(os.listdir(DST)): print("  ", n)

# Optional, baselines only: which parts to run (default "zeroshot,bct,stress")
# os.environ["Q216D_BASE_PARTS"] = "zeroshot,bct,stress"
