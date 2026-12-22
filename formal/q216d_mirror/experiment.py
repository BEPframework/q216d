"""Q216D v3. Run with python experiment.py PATH_TO_q216d_fixed.py."""
import sys, hashlib, importlib.util, json, statistics
from pathlib import Path
if not __debug__: raise RuntimeError("enable assertions")
path=Path(sys.argv[1])
sha=hashlib.sha256(path.read_bytes()).hexdigest()
assert sha=='b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b'
spec=importlib.util.spec_from_file_location('engine',path)
Q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)
U=Q.ONE
orig=Q.Dimension.update_stability
def run(switch,reset):
    def modified(d,t,boost=0):
        old=d.state
        orig(d,t,boost)
        if d.state!=old:
            if not reset: d.stab-=Q.DELTA_RESTORE
            if not switch: d.state=old
    Q.Dimension.update_stability=modified if not(switch and reset) else orig
    windows=[]
    floors=[]
    for seed in range(4):
        th=Q.Thruster(seed,speed="0",sigma="0")
        for _ in range(500): th.update()
        for block in range(4):
            rows=[]
            for _ in range(500):
                th.update()
                rows.append([d.mag for d in th.densities])
            windows.extend(max(v)-min(v) for v in zip(*rows))
        floors.append(sum(d.stab==Q.STAB_MIN for den in th.densities for d in den.dims if d.idx!=4))
    Q.Dimension.update_stability=orig
    return dict(windows=len(windows),minimum=min(windows)/U,median=statistics.median(windows)/U,
                maximum=max(windows)/U,at_floor_of_96=floors)
if __name__=='__main__':
    res={'engine':sha}
    for s,r in [(True,True),(False,True),(True,False),(False,False)]:
        k=f'switch={s},restore={r}'
        res[k]=run(s,r)
        print(k,res[k],flush=True)
    Path('ablation.json').write_text(json.dumps(res,indent=2))

