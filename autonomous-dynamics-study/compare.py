"""EXPLORATORY comparison of links between densities. Development seeds. No decision rule; no performance claim."""
import json, sys, numpy as np
from multiprocessing import Pool
from linked import *
T,W0,T0,T1,NOFF=1600,400,600,700,12
TAB=None
def init():
    global TAB
    z=np.load("tables.npz"); TAB=[(z[f"t{i}"],z[f"r{i}"]) for i in range(NOFF)]
def conf(name,kind,g,**k): return dict(name=name,kind=kind,g=g,**k)
def trial(cfg,i,b,matched=1):
    rng=np.random.default_rng([777,i]); G=graph(cfg["kind"],rng); tab,rot=TAB[i%NOFF]; k0=int(rng.integers(12)); perm=rng.permutation(12) if cfg.get("gate")=="perm" else None
    kw={k:v for k,v in cfg.items() if k in("sys","sw","rest","drain","lin","w")}
    if cfg.get("shuf"):
        from adapter import random_matching,pairs_from_matching; import random
        kw["pairs"]=np.ascontiguousarray(pairs_from_matching(random_matching(random.Random(i))),np.int32)
    return sim(tab,rot,G,cfg["g"],50000+i,matched=matched,gate=int(bool(cfg.get("gate"))),perm=perm,k0=k0,t0=T0,t1=T1,b=b,**kw),G,k0
def work(a):
    cfg,N=a; base=[];R={b:[] for b in(2,4,8)};RM=[];meta=[]
    for i in range(N):
        (S0,M0),G,k0=trial(cfg,i,0); base.append((S0,M0)); D=G[2][k0]; meta.append(D)
        for b in R:
            (S,M),_,_=trial(cfg,i,b); R[b].append(S-S0)
            if b==8: RM.append(M-M0)
    S0=np.stack([x[0] for x in base]); M0=np.stack([x[1] for x in base]); D=np.stack(meta); off=np.arange(N)%NOFF
    cm=lambda X:X-np.stack([X[off==o].mean(0) for o in range(NOFF)])[off]      # remove the shared-clock average
    A=[]; ZS=cm(S0)[:,W0:]; ZM=cm(M0)[:,W0:]
    adj=D  # correlations use graph neighbours, rebuilt per trial
    cs,cm_,cf=[],[],[]
    for i in range(N):
        rng=np.random.default_rng([777,i]); G=graph(cfg["kind"],rng)[2] if cfg["kind"]!="none" else graph("ring")[2]
        c=np.corrcoef(ZS[i].T); m=np.corrcoef(ZM[i].T); cs.append(c[G==1].mean()); cm_.append(m[G==1].mean()); cf.append(c[(G>=3)].mean() if (G>=3).any() else np.nan)
    win=slice(T0,T1+100); out=dict(cfg={k:v for k,v in cfg.items()},N=N)
    def bydist(R,b=None):
        r=np.stack(R)[:,win].mean(1); DD=D if cfg["kind"]!="none" else np.stack([graph("ring")[2][int(np.where(d==0)[0][0])] for d in D])
        f=lambda m:np.array([r[i][m(DD[i])].mean() if m(DD[i]).any() else np.nan for i in range(N)]); return f(lambda d:d==0),f(lambda d:d==1),f(lambda d:d==2),f(lambda d:(d>=3))
    d={b:bydist(R[b]) for b in R}; bs=np.random.default_rng(3).integers(0,N,(2000,N)); a0,a1,a2,a3=d[8]
    out["prop"]=a1.mean()/a0.mean(); out["prop_ci"]=np.quantile(a1[bs].mean(1)/a0[bs].mean(1),[.025,.975]).tolist()
    out["d2"]=np.nanmean(a2)/a0.mean() if np.isfinite(a2).any() else None; out["far"]=np.nanmean(a3)/a0.mean() if np.isfinite(a3).any() else None
    out["dose_target"]=[d[b][0].mean() for b in d]; out["dose_neigh"]=[d[b][1].mean() for b in d]
    m=bydist(RM); out["mag_target"],out["mag_neigh"]=m[0].mean(),m[1].mean(); mb=m[1][bs].mean(1); out["mag_neigh_ci"]=np.quantile(mb,[.025,.975]).tolist()
    cs=np.array(cs); out["corr_S"]=cs.mean(); out["corr_M"]=np.mean(cm_); out["corr_far"]=float(np.nanmean(cf)) if np.isfinite(cf).any() else None
    P=np.clip(a1[bs].mean(1)/a0[bs].mean(1),0,1); J=np.clip(1-cs[bs].mean(1),0,1); h=2*P*J/(P+J+1e-12); out["index"]=float(2*max(out["prop"],0)*(1-cs.mean())/(max(out["prop"],0)+1-cs.mean())); out["index_ci"]=np.quantile(h,[.025,.975]).tolist()
    out["meanS"],out["sdS"],out["sdM"]=S0[:,W0:].mean(),S0[:,W0:].std(1).mean(),M0[:,W0:].std(1).mean()
    tr=np.array([R[8][i][:,np.where(D[i]==0)[0][0]] for i in range(N)]).mean(0); s=np.convolve(tr,np.ones(20)/20,"same"); pk=s[T0:T1+50].max(); above=np.where(np.abs(s[T1:T-20])>.1*pk)[0]; out["recover"]=int(above[-1]+1) if len(above) else 0
    return out
if __name__=="__main__":
    import os
    if not os.path.exists("tables.npz"):
        offs=[f"{x:.4f}" for x in np.random.default_rng(5).uniform(0,1000,NOFF)]
        with Pool(2) as p: r=p.starmap(tables,[(o,T) for o in offs])
        np.savez("tables.npz",**{f"t{i}":x[0] for i,x in enumerate(r)},**{f"r{i}":x[1] for i,x in enumerate(r)})
    init(); v3=conf("v3 unlinked","none",0)
    X=np.stack([trial(v3,i,0)[0][0] for i in range(120)])[:,W0:]; mu,sd=X.mean(),X.std(1).mean(); z=X-X.mean(1,keepdims=True); rho=float(((z[:,10:]*z[:,:-10]).mean()/(z**2).mean())**.1)
    lin=[mu,1-rho,sd*np.sqrt(3*(1-rho**2))]
    dr=np.linspace(.01,.06,26); ms=[np.mean([trial(dict(kind="none",g=0,sys=1,drain=x),i,0)[0][0][W0:].mean() for i in range(24)]) for x in dr]; drain=float(np.interp(-mu,-np.array(ms),dr))
    # observer agreement rate between ring neighbours, for equal average link strength
    def agree(permuted):
        f=[]
        for i in range(60):
            tab,rot=TAB[i%NOFF]; pm=np.random.default_rng([777,i]).permutation(12) if permuted else np.arange(12); O=sim(tab,rot,graph("none"),0,50000+i,obs=True)[2][W0:][:,pm]; f.append((O==np.roll(O,1,1)).mean())
        return float(np.mean(f))
    fa,fp=agree(0),agree(1); wa=(1.5/(.5+fa),.5/(.5+fa)); wp=(1.5/(.5+fp),.5/(.5+fp))
    print("v3 mean/sd of stability",round(mu,3),round(sd,3),"rho",round(rho,4),"| plain reset drain",round(drain,4),"| observer agreement",round(fa,3),round(fp,3))
    N=480; C_=[v3]
    for g in (10,40,100,160):
        C_+=[conf("ring","ring",g),conf("mirror pairs","mirror",g),conf("random pairs","randpair",g),conf("ring+mirror","ring+mirror",g),conf("ring+random","ring+rand",g),
             conf("ring, observer-gated","ring",g,gate="obs",w=wa),conf("ring, wrong-observer gate","ring",g,gate="perm",w=wp),
             conf("ring, no switching","ring",g,sw=0),conf("ring, no restoration","ring",g,rest=0),conf("ring, shuffled lanes","ring",g,shuf=1),
             conf("plain reset ring","ring",g,sys=1,drain=drain),conf("linear units ring","ring",g,sys=2,lin=lin)]
    with Pool(2,init) as p: O=p.map(work,[(c,N) for c in C_],chunksize=1)
    json.dump(O,open("compare.json","w"),default=float,indent=1)
    # native-stream artefact: unlinked engine, pulse on one density
    art=[]
    for i in range(240):
        for m in (1,0):
            (a,_),G,k0=trial(v3,i,0,m); (b,_),_,_=trial(v3,i,8,m); d=np.delete(b-a,k0,1)[T0:T1+100]; art.append((m,(d!=0).any(),np.abs(d).mean(),d.mean()))
    for m in (1,0): z=[x for x in art if x[0]==m]; print("matched draws" if m else "native stream","| trials where unlinked densities changed:",np.mean([x[1] for x in z]),"| mean |diff|",round(np.mean([x[2] for x in z]),4),"| signed mean",round(np.mean([x[3] for x in z]),4),"+/-",round(1.96*np.std([x[3] for x in z])/np.sqrt(len(z)),4))
    f=lambda x:"  -  " if x is None else f"{x:5.2f}"
    print(f"{'system':26s} g   prop [95% CI]       d2    far  | corrS corrM | index [CI]        | magN [CI]            | meanS sdS sdM | recover | dose target / neighbour")
    for o in O: print(f"{o['cfg']['name']:26s}{o['cfg']['g']:4d} {o['prop']:.3f} [{o['prop_ci'][0]:.3f},{o['prop_ci'][1]:.3f}] {f(o['d2'])} {f(o['far'])} | {o['corr_S']:.2f} {o['corr_M']:.2f} | {o['index']:.3f} [{o['index_ci'][0]:.3f},{o['index_ci'][1]:.3f}] | {o['mag_neigh']:.4f} [{o['mag_neigh_ci'][0]:.4f},{o['mag_neigh_ci'][1]:.4f}] | {o['meanS']:.2f} {o['sdS']:.3f} {o['sdM']:.3f} | {o['recover']:4d} | {np.round(o['dose_target'],3)} {np.round(o['dose_neigh'],3)}")
