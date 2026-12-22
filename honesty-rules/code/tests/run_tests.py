"""Run every test here on a tiny random model (CPU, no download). Needs torch, transformers and peft.
Usage: python run_tests.py [name ...]     Each test runs in its own temporary folder, so nothing is written to the repository."""
import glob, os, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); names = sys.argv[1:]
bad = []
for f in sorted(glob.glob(os.path.join(here, "test_*.py"))):
    n = os.path.basename(f)[:-3]
    if names and n not in names: continue
    with tempfile.TemporaryDirectory() as d:
        t = time.time(); r = subprocess.run([sys.executable, "-B", f], cwd=d, capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, CUDA_VISIBLE_DEVICES="", PYTHONIOENCODING="utf-8"))
    print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {n} ({time.time() - t:.0f} s)", flush=True)
    if r.returncode: bad.append(n); print(r.stderr[-1500:])
print("all passed" if not bad else f"failed: {bad}"); sys.exit(bool(bad))
