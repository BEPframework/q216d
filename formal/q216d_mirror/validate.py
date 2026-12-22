"""Use an unmodified q216d_fixed.py path. Standard library only."""
import hashlib,importlib.util,json,sys
from pathlib import Path
from collections import Counter
from math import comb
from itertools import product
if not __debug__: raise RuntimeError("Assertions must be enabled")
p=Path(sys.argv[1]).resolve()
sha=hashlib.sha256(p.read_bytes()).hexdigest()
assert sha=="b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b"
spec=importlib.util.spec_from_file_location('fixed',p)
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
for n in range(11):
    actual=Counter(x.count(1) for x in product(range(3),repeat=n))
    assert all(actual[k]==comb(n,k)*2**(n-k) for k in range(n+1))
    assert sum(actual[k]*2**k for k in actual)==4**n
assert [Q.ONE,Q.STAB_MIN,Q.THETA,Q.DELTA_RESTORE,Q.DRAIN_CAP,Q.mul(Q.mul(-Q.HALF,Q.q("0.12")),Q.NOISE_K),Q.THETA5_V3,Q.LOW_V3]==[4294967296,85899346,944892805,2362232013,236223201,-463856468,858993459,300647711]
drop=236223201+463856468
floor=Q.STAB_MIN+Q.DELTA_RESTORE
counts=Counter();examples={};gaps=Counter()
for seed in range(216,224):
    t=Q.Thruster(seed,engine='v3')
    last={};before={}
    for step in range(1,501):
        for k,d in enumerate(t.densities):
            pressure=[0,0]
            for j,l in enumerate(d.dims):
                before[k,j]=(l.active_r,l.stab,l.state,l.obs)
                if j!=4:pressure[l.state]+=(l.stab-Q.THETA)//8
            a,b=pressure
            before[k,9]='void-obs' if a>Q.THETA5_V3>b else 'vec-obs' if b>Q.THETA5_V3>a else 'mirror' if max(a,b)<Q.LOW_V3 else d.dims[4].obs
        t.update()
        for k,d in enumerate(t.densities):
            assert d.dims[4].obs==before[k,9]
            assert d.dims[4].stab==(sum(l.stab for j,l in enumerate(d.dims) if j!=4)+4)//8
            counts['observer_updates']+=1
            for j,l in enumerate(d.dims):
                assert Q.STAB_MIN<=l.stab<=Q.ONE
                if j==4:continue
                counts['ordinary_updates']+=1
                old,s,pol,_=before[k,j]
                assert l.stab>=s-drop
                if (k,j) in last:
                    age=step-last[k,j]
                    if age<=2:
                        counts['protected_updates']+=1
                        assert l.stab>=floor-age*drop and pol==l.state
                if pol==l.state:continue
                assert floor<=l.stab<Q.THETA+Q.DELTA_RESTORE
                if (k,j) in last:
                    gaps[age]+=1
                last[k,j]=step
                counts['flips']+=1
                route=f'R{old}_to_R{l.active_r}'
                if old in [1,2,3,7,8,9]:
                    group,value=l.contribution()
                    if old in (1,2):assert group==('dyn' if old==1 else 'geo')
                    if old in (8,9):assert group=='base' and value==0
                    counts[route]+=1
                    if value!=0 or group=='base':
                        examples.setdefault(route,dict(seed=seed,step=step,density=k+1,lane=j+1,signal=l.sig,stability=l.stab,group=group,value=value))
result=dict(hash=sha,counts=counts,minimum_observed_gap=min(gaps),examples=examples,checked_n='0 through 10')
print(json.dumps(result,indent=2))
Path('validation.json').write_text(json.dumps(result,indent=2))

