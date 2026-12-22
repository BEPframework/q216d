"""Test the finite draw construction. Uses the engine loaded by experiment.py."""
from experiment import Q,U,sha
from pathlib import Path
import json
G=Q.GONE
class Draw:
    def __init__(self,d): self.d=d
    def begin(self,i):
        self.count=0
        self.flip=(i==27 or (i==13 and self.d.active_r>5))
    def random(self):
        self.count+=1
        assert self.count<=2
        if self.count==1: return U//8-1
        return U//16-1 if self.flip else U//8
def targets(den):
    for n in range(27,10000):
        ts=Q.mul(n*Q.Thruster.DT,den.freq_mult)
        r=(2*ts<<28)%Q.TWO_PI_G
        if 70*G<=100*r<=78*G:
            yield n
def trial(den,n,mask):
    lanes=[d for d in den.dims if d.idx!=4]
    for k,d in enumerate(lanes):
        d.rng=Draw(d)
        d.state=(mask>>k)&1
        d.stab=U
    den.mag=0
    for i in range(1,28):
        for d in lanes: d.rng.begin(i)
        den.update((n-27+i)*Q.Thruster.DT)
        if i==13: assert all(d.active_r<=4 for d in lanes)
        if i==26:
            assert all(d.stab==Q.STAB_MIN and d.active_r<=4 for d in lanes)
            low=den.mag
        if i==27: assert all(d.active_r>=6 and d.stab==Q.STAB_MIN+Q.DELTA_RESTORE for d in lanes)
    assert low*1000<31*U and den.mag*1000>990*U and (den.mag-low)*100>95*U
    return low,den.mag
assert Q.mul(Q.P_FLIP,Q.div(Q.THETA-Q.STAB_MIN,Q.THETA))>U//16
out=[]
for den in Q.Thruster(216).densities:
    n=next(targets(den))
    vals=[trial(den,n,mask) for mask in range(256)]
    out.append(dict(density=den.level,step=n,max_low=max(a for a,b in vals)/U,
                    min_high=min(b for a,b in vals)/U,min_gap=min(b-a for a,b in vals)/U))
print('PASS',256*len(out),'cases',min(x['min_gap'] for x in out))
Path('witness.json').write_text(json.dumps(dict(engine=sha,results=out),indent=2))

