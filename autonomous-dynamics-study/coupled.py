"""EXPLORATORY: ring coupling of densities through the unchanged ext_boost port. boost_k = g*(mean stability of 2 neighbours - own)."""
import numpy as np, q216d_fixed as Q
from adapter import DrivenThruster
from multiprocessing import Pool
def run(a):
    seed,g,arm=a; T=4000; kw=dict(restoration=False) if arm=="restore_off" else dict(switching=False) if arm=="switch_off" else {}
    t=DrivenThruster(seed,**kw); S=np.empty((T,12)); M=np.empty((T,12)); s=np.array([Q.to_float(d.dims[4].stab) for d in t.densities])
    for n in range(T):
        b=g*((np.roll(s,1)+np.roll(s,-1))/2-s)
        t.step([Q.q(f"{x:.12f}") for x in np.repeat(b,8)])
        s=np.array([sum(Q.to_float(x.stab) for i,x in enumerate(d.dims) if i!=4)/8 for d in t.densities]); S[n]=s; M[n]=[Q.to_float(d.mag) for d in t.densities]
    return a,S[1000:],M[1000:]
if __name__=="__main__":
    cfg=[(9300+s,g,arm) for g,arm in ((0,"full"),(10,"full"),(40,"full"),(100,"full"),(40,"switch_off"),(40,"restore_off")) for s in range(4)]
    with Pool(2) as p: R=p.map(run,cfg,chunksize=1)
    print("g arm | neighbour corr of stability, opposite-density corr | same for magnitude | median 500-step magnitude range   (clock mean over seeds removed)")
    for i in range(0,len(R),4):
        Ss=np.stack([r[1] for r in R[i:i+4]]); Ms=np.stack([r[2] for r in R[i:i+4]]); o=[]
        for X in (Ss,Ms):
            X=X-X.mean(0); C=np.mean([np.corrcoef(x.T) for x in X],0); o+= [np.mean([C[k,(k+1)%12] for k in range(12)]),np.mean([C[k,(k+6)%12] for k in range(12)])]
        print(R[i][0][1:],np.round(o,3),round(np.median([np.ptp(Ms[:,j:j+500],1) for j in range(0,3000,500)]),3))
