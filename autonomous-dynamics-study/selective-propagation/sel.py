import json,numpy as np,os
from multiprocessing import Pool
from linked_sel import *
import linked as OLD
T,T0,T1,NOFF,GN=900,600,700,12,40
TAB=None; RING=graph("ring")
old=json.load(open("compare.json")); DR=[o for o in old if o["cfg"].get("sys")==1][0]["cfg"]["drain"]
def init():
    global TAB
    z=np.load("tables.npz"); TAB=[(z[f"t{i}"],z[f"r{i}"]) for i in range(NOFF)]
def one(a,seed,mask,b,ws=None):
    rng=np.random.default_rng([888,seed]); perm=rng.permutation(12) if a["gate"]=="wrong" else None
    g={"plain":0,"obs":1,"wrong":1,"diff":2,"med":3}[a["gate"]]
    tab,rot=TAB[seed%NOFF]
    return sim(tab,rot,RING,GN,seed,sys=a["sys"],drain=DR,gate=g,perm=perm,w=a.get("w",(1.,1.)),mask=mask,t0=T0,t1=T1,b=b,tau=a.get("tau",0.),ws=ws,sw=a.get("sw",1))[0]
def share(a,n=60):
    w=np.zeros(2)
    for s in range(70000,70000+n): one(a,s,0,0,w)
    return w[1]/w.sum()
def cal(a,target=None):
    w=(1.5,.5)
    for _ in range(8):
        if target is not None:
            lo,hi=0.,1.
            for _ in range(12):
                m=(lo+hi)/2
                if share(dict(a,w=w,tau=m),12)<target: lo=m
                else: hi=m
            a=dict(a,tau=(lo+hi)/2)
        f=share(dict(a,w=w)); n=(3/(1+2*f),1/(1+2*f)); d=abs(n[0]-w[0]); w=n
        if d<1e-3: break
    return dict(a,w=w,open=float(share(dict(a,w=w))))
def job(x):
    a,s=x; k=int(np.random.default_rng([999,s]).integers(12)); W=slice(T0,T1+100); l,r=(k-1)%12,(k+1)%12
    z=one(a,s,0,0)[W]; u=(one(a,s,1<<k,8)[W]-z).mean(0); v=(one(a,s,(1<<l)|(1<<r),8)[W]-z).mean(0)
    return u[k],(u[l]+u[r])/2,(v[l]+v[r])/2,v[k],(u[(k+2)%12]+u[(k-2)%12])/2
if __name__=="__main__":
    if not os.path.exists("tables.npz"):
        offs=[f"{x:.4f}" for x in np.random.default_rng(5).uniform(0,1000,NOFF)]
        with Pool(2) as p: R=p.starmap(tables,[(o,T) for o in offs])
        np.savez("tables.npz",**{f"t{i}":x[0] for i,x in enumerate(R)},**{f"r{i}":x[1] for i,x in enumerate(R)})
    init()
    # checks: new library equals the old one with a single pulse; masks work
    tab,rot=TAB[0]
    A=OLD.sim(tab,rot,RING,40,5,k0=3,t0=600,t1=700,b=8)[0]; B=sim(tab,rot,RING,40,5,mask=8,t0=600,t1=700,b=8)[0]; assert (A==B).all()
    A=OLD.sim(tab,rot,RING,40,5,gate=1,w=(1.4,.4),k0=3,t0=600,t1=700,b=8)[0]; B=sim(tab,rot,RING,40,5,gate=1,w=(1.4,.4),mask=8,t0=600,t1=700,b=8)[0]; assert (A==B).all(); print("library checks pass")
    o=cal(dict(name="Q216D observer",sys=0,gate="obs"))
    arms=[dict(name="Q216D plain",sys=0,gate="plain"),o,cal(dict(name="Q216D wrong observer",sys=0,gate="wrong")),cal(dict(name="Q216D difference gate",sys=0,gate="diff"),o["open"]),dict(name="Q216D median",sys=0,gate="med"),
          dict(name="Reset units plain",sys=1,gate="plain"),cal(dict(name="Reset units difference gate",sys=1,gate="diff"),o["open"]),dict(name="Reset units median",sys=1,gate="med")]
    N=1920; X={}
    with Pool(2,init) as p:
        for a in arms: X[a["name"]]=np.array(p.map(job,[(a,80000+i) for i in range(N)],chunksize=40))
    bs=np.random.default_rng(1).integers(0,N,(4000,N))
    def st(x,i=None):
        m=x.mean(0) if i is None else x[i].mean(1); m=np.moveaxis(m,-1,0); s=m[1]/m[0]; h=m[3]/m[2]; return s,h,h/(2*s),m[4]/m[0]
    q=lambda v:np.quantile(v,[.025,.975]); out={}
    print(f"{'rule':30s} open  weights      single  shared  selectivity [95% CI]")
    for a in arms:
        s=st(X[a['name']]); B=st(X[a['name']],bs); a.update(single=s[0],shared=s[1],selectivity=s[2],ci=q(B[2]).tolist(),single_ci=q(B[0]).tolist(),shared_ci=q(B[1]).tolist(),two_away=s[3])
        print(f"{a['name']:30s} {a.get('open',1):.2f} {str(np.round(a.get('w',(1,1)),2)):12s} {s[0]:.3f}   {s[1]:.3f}   {s[2]:.3f} [{a['ci'][0]:.3f}, {a['ci'][1]:.3f}]  tau {a.get('tau',0):.3f}")
    o=st(X["Q216D observer"],bs)[2]; D={}
    for a in arms:
        if a["name"]!="Q216D observer": d=o-st(X[a["name"]],bs)[2]; D[a["name"]]=[float(np.mean(d)),*q(d).tolist()]; print("observer minus",a["name"],np.round(D[a["name"]],3))
    json.dump(dict(arms=arms,observer_minus=D,N=N),open("selective.json","w"),default=float,indent=1)
