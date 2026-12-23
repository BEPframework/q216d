"""Exploratory follow-up. Freeze permutations independently of data."""
import matrix_dual as base
import numpy as np,json
from pathlib import Path
old=base.weights
def variants(n):
    w=old(n)
    rng=np.random.default_rng(941+n)
    j=np.arange(n)
    half=rng.permutation(n//2)
    pair=np.r_[half,n-1-half[::-1]]
    free=rng.permutation(j)
    for name,idx in [('pair',pair),('free',free)]:
        for kind in ['mirror','linear','square']:
            w[name+'_'+kind]=w[kind][idx]
    return w
def null_test(n):
    # For any two fixed weight columns, a nonzero cross product is a blind direction.
    w=variants(n)
    out={}
    for name,H in w.items():
        block=H[:3]
        e=np.cross(block[:,0],block[:,1])
        if not e.any():continue
        assert e.astype(object)@block[:,0].astype(object)==0
        assert e.astype(object)@block[:,1].astype(object)==0
        out[name]={'error':e.tolist(),'missed_by':[k for k,z in w.items() if not any(e.astype(object)@z[:3].astype(object))]}
    return out
if __name__=='__main__':
    base.weights=variants
    data={'runs':[base.test(108,40391),base.test(216,80059)],'counterexamples':{str(n):null_test(n) for n in [108,216]}}
    Path('matrix_holdout.json').write_text(json.dumps(data,indent=2))

