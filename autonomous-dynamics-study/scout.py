"""EXPLORATORY scout for the autonomous-dynamics study. Development seeds only; no decision rule."""
import json, time, random as _r, sys
from multiprocessing import Pool
import numpy as np
import q216d_fixed as Q
from adapter import DrivenThruster, random_matching, _density_update
from reservoirs import CommonDraw, _step_common
ARMS = {"full":{}, "shuffled":{"m":1}, "switch_off":{"switching":False}, "restore_off":{"restoration":False}, "both_off":{"switching":False,"restoration":False}}
def make(seed, arm):
    k = dict(ARMS[arm])
    if k.pop("m", 0): k["matching"] = random_matching(_r.Random(f"m{seed}"))
    return DrivenThruster(seed, sigma="0.12", phase_offset="0", **k)
def series(a):
    """magnitudes and mean stability, 12 densities"""
    seed, arm, T, sched = a
    t = make(seed, arm); M = np.empty((T,12)); S = np.empty((T,12)); fl = np.empty(T)
    for n in range(T):
        b = [Q.q(str(sched[n*len(sched)//T]))]*96
        t.step(b)
        M[n] = [Q.to_float(d.mag) for d in t.densities]
        S[n] = [Q.to_float(d.dims[4].stab) for d in t.densities]
        fl[n] = sum(x.flips for d in t.densities for x in d.dims)
    return seed, arm, sched, M, S, np.diff(fl, prepend=0)
def coupling(a):
    """Lane-indexed draws. Perturb density 0 only at step 500: does any other density ever change? Does density 0 return?"""
    seed, arm, target = a
    A, B = make(seed, arm), make(seed, arm); cd = CommonDraw(f"c{seed}"); z=[0]*96
    other = 0; same_since = None; T = 3000
    for n in range(T):
        if n == 500:
            for i,x in enumerate(B.densities[0].dims):
                if i != 4: x.stab = Q.q(target)
        _step_common(A, z, cd); _step_common(B, z, cd)
        st = lambda t,k: [(x.stab,x.state,x.obs,x.sig) for x in t.densities[k].dims]+[t.densities[k].mag]
        other += any(st(A,k) != st(B,k) for k in range(1,12))
        if n >= 500:
            if st(A,0) == st(B,0):
                if same_since is None: same_since = n-500
            else: same_since = None
    return seed, arm, target, other, same_since
def lanecoupling(a):
    """Perturb ONE lane of density 0; count steps on which any other ordinary lane's stability or pole differs."""
    seed, lane = a
    A, B = make(seed,"full"), make(seed,"full"); cd = CommonDraw(f"l{seed}"); z=[0]*96; diff={}
    for n in range(3000):
        if n == 500: B.densities[0].dims[lane].stab = Q.q("0.02")
        _step_common(A,z,cd); _step_common(B,z,cd)
        for i in range(9):
            if i in (4,lane): continue
            x,y=A.densities[0].dims[i],B.densities[0].dims[i]
            if (x.stab,x.state)!=(y.stab,y.state): diff[i]=diff.get(i,0)+1
    return seed, lane, diff
if __name__ == "__main__":
    T=6000; out={}
    with Pool(2) as p:
        c = p.map(coupling, [(s,"full",v) for s in (9001,9002,9003) for v in ("0.02","1.0")]+[(9001,"restore_off","1.0")])
        print("COUPLING (seed, arm, set to, steps any OTHER density differed, step after which density 0 is identical again)"); [print(" ",x) for x in c]
        l = p.map(lanecoupling, [(9001,i) for i in (0,1,2,3,5,6,7,8)])
        print("LANE COUPLING (seed, perturbed lane index, {other lane: steps differing of 2500})"); [print(" ",x) for x in l]
        R = p.map(series, [(9100+s,a,T,(0,)) for a in ARMS for s in range(8)], chunksize=1)
        B = p.map(series, [(9200+s,"full",T,(0,b,0)) for b in (1,2,4,8) for s in range(4)], chunksize=1)
    np.savez_compressed("scout.npz", **{f"{a}|{s}|M":M for s,a,_,M,S,f in R}, **{f"{a}|{s}|S":S for s,a,_,M,S,f in R}, **{f"{a}|{s}|F":f for s,a,_,M,S,f in R},
      **{f"boost{sc[1]}|{s}|S":S for s,a,sc,M,S,f in B}, **{f"boost{sc[1]}|{s}|F":f for s,a,sc,M,S,f in B}, **{f"boost{sc[1]}|{s}|M":M for s,a,sc,M,S,f in B})
