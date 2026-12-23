import numpy as np,json
from pathlib import Path
d=np.load('states.npz')
lags=[0,1,5,10,20,40,80,120]
B=2048
def score(x):
    train=x[:,:B].reshape(2*B,-1).astype(float)
    mu=train.mean(axis=0)
    scale=train.std(axis=0)
    scale[scale==0]=1
    z=(train-mu)/scale
    y=np.repeat([-1,1],B)
    w=np.linalg.solve(z.T@z+np.eye(z.shape[1]),z.T@y)
    yes=((x[:,B:]-mu)/scale)@w>0
    return ((~yes[0]).astype(float)+yes[1])/2
out={}
primary={}
for arm in d.files:
    a=d[arm]
    assert a.shape==(8,2,4096,16)
    out[arm]={}
    for view,k in [('stability',8),('plus_poles',16)]:
        scores=np.array([score(x[:,:,:k]) for x in a])
        avg=scores[3:7].mean(axis=0)
        if k==8: primary[arm]=avg
        out[arm][view]=dict(by_lag=dict(zip(lags,scores.mean(axis=1).tolist())),mean=float(avg.mean()))
    diff=np.any(a[:,0,B:,:8]!=a[:,1,B:,:8],axis=2)
    out[arm]['different_fraction']=dict(zip(lags,diff.mean(axis=1).tolist()))
idx=np.random.default_rng(2161206).integers(0,B,(4000,B))
out['comparisons']={}
for arm in ['fixed','shuffled','reset']:
    delta=primary['mirror']-primary[arm]
    lo,hi=np.percentile(delta[idx].mean(axis=1),[2.5,97.5])
    out['comparisons'][arm]=dict(delta=float(delta.mean()),interval=[float(lo),float(hi)],passed=bool(delta.mean()>=.02 and lo>0))
out['passed']=all(v['passed'] for v in out['comparisons'].values())
Path('results.json').write_text(json.dumps(out,indent=2))
for key in d.files:
    print(key,*[round(out[key][v]['mean'],5) for v in ('stability','plus_poles')])
    print([[round(f,4) for f in z.values()] for z in [out[key]['stability']['by_lag'],out[key]['different_fraction']]])
print(out['comparisons'])

