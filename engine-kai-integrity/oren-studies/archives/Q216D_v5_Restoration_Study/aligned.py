"""Q216D v3. Run with python aligned.py PATH_TO_q216d_fixed.py."""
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
class Lane:
    def random(self):
        return next(self.draws)
def advance(th,lanes):
    for lane in lanes:
        lane.draws=iter((th.rng.random(),th.rng.random()))
    th.update()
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
    per_seed={}
    for seed in range(216,220):
        th=Q.Thruster(seed)
        lanes=[]
        for den in th.densities:
            for d in den.dims:
                if d.idx!=4:
                    d.rng=Lane()
                    lanes.append(d.rng)
        assert len(lanes)==96
        for _ in range(500): advance(th,lanes)
        for block in range(4):
            rows=[]
            for _ in range(500):
                advance(th,lanes)
                rows.append([d.mag for d in th.densities])
            windows.extend(max(v)-min(v) for v in zip(*rows))
        per_seed[seed]=windows[-48:]
        floors.append(sum(d.stab==Q.STAB_MIN for den in th.densities for d in den.dims if d.idx!=4))
    Q.Dimension.update_stability=orig
    return dict(windows=len(windows),minimum=min(windows)/U,median=statistics.median(windows)/U,
                maximum=max(windows)/U,at_floor_of_96=floors,raw_ranges=per_seed)
if __name__=='__main__':
    res={'engine':sha}
    for s,r in [(True,True),(False,True),(True,False),(False,False)]:
        k=f'switch={s},restore={r}'
        res[k]=run(s,r)
        print(k,res[k]["median"],flush=True)
    Path('aligned.json').write_text(json.dumps(res,indent=2))

