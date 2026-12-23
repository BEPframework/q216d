"""Optional lab replication against the unmodified December engine.
Place q216d_fixed.py alongside this script. Only default v3 and uniform parameters.
No safeguard, independent strand or encryption function is implemented here.
"""
import random,time,statistics,hashlib,json
from pathlib import Path
import q216d_fixed as Q
from mirror_count import canonical,enumerate_maps
digest=hashlib.sha256(Path(Q.__file__).read_bytes()).hexdigest()
assert digest=='b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b'
class Reuse(Q.Dimension):
    def compute(self,t):
        r=self.active_r
        key=canonical(r)
        sig=self.memo[key]
        if sig is None:
            sig=Q.compute_signal(r,t,self.params,self.psi_prev)
            self.memo[key]=sig
        self.sig=sig
        if r==6:self.compassion+=Q.DELTA_C
        return sig
class Fast(Q.Thruster):
    def __init__(self,seed,offset):
        super().__init__(seed,phase_offset=offset)
        for row in self.densities:
            memo=[None]*10
            for d in row.dims:
                assert vars(d.params)==vars(self.params)
                d.__class__=Reuse
                d.memo=memo
    def update(self):
        for row in self.densities:row.dims[0].memo[:]=[None]*10
        super().update()
def state(t):
    return (t.n,t.t,t.rng.s,t.re,t.im,t.mag,t.state_int(),[(row.re,row.im,row.mag,row.terms,
        [(d.sig,d.stab,d.state,d.obs,d.flips,d.compassion,d.psi_prev) for d in row.dims]) for row in t.densities])
def main():
    rows=[]; order=random.Random(21612)
    for i,offset in enumerate(['0','1','2','10','23','51','1000','10000']):
        a=Q.Thruster(71600+i,phase_offset=offset);b=Fast(71600+i,offset)
        ts=[[],[]];calls=0
        for step in range(320):
            for j in order.sample([0,1],2):
                t=(a,b)[j];start=time.perf_counter_ns();t.update();elapsed=time.perf_counter_ns()-start
                if step>=20:ts[j].append(elapsed/1000)
            assert state(a)==state(b),(i,step)
            if step>=20:calls+=sum(sum(x is not None for x in row.dims[0].memo) for row in b.densities)
        rows.append(dict(seed=71600+i,offset=offset,reference_us=statistics.median(ts[0]),reuse_us=statistics.median(ts[1]),calls=calls))
    result=dict(sha256=digest,counts=enumerate_maps(),compared=2560,measured=2400,baseline_calls=2400*108,
        reuse_calls=sum(x['calls'] for x in rows),median_percent_saved=statistics.median(100*(1-x['reuse_us']/x['reference_us']) for x in rows),rows=rows)
    print(json.dumps(result,indent=2))
    Path('results.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()

