"""Run in a clean output directory. With no engine argument, re-score supplied primary states."""
import subprocess,sys,tempfile,json
from pathlib import Path
here=Path(__file__).resolve().parent
dest=Path('replication')
dest.mkdir(exist_ok=False)
def run(script,*args):
    subprocess.run([sys.executable,str(here/script),*args],cwd=dest,check=True)
def compare(name):
    got=json.loads((dest/'results.json').read_text())
    expected=json.loads((here/name).read_text())
    if got!=expected: raise ValueError(f'check differences against {name}')
    (dest/'results.json').rename(dest/name)
    print(name,'matches',flush=True)
if len(sys.argv)>1:
    engine=str(Path(sys.argv[1]).resolve())
    run('pulse.py',engine)
else:
    import shutil
    shutil.copyfile(here/'states.npz',dest/'states.npz')
run('score.py')
compare('results.json')
(dest/'states.npz').rename(dest/'primary.npz')
if len(sys.argv)>1:
    for tick in (154,178,203,227):
        run('timing.py',engine,str(tick))
        run('score.py')
        compare(f'time{tick}.json')

