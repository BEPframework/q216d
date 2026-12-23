import numpy as np, time
Z=np.load("scout.npz"); arms=["full","shuffled","switch_off","restore_off","both_off"]; B0=1000
g=lambda a,s,k: Z[f"{a}|{9100+s}|{k}"]
def win(M,w=500): 
    n=len(M)//w; return np.median([np.ptp(M[i*w:(i+1)*w],0) for i in range(n)])
def specent(x):
    p=np.abs(np.fft.rfft(x-x.mean()))[1:]**2; p/=p.sum(); return -(p*np.log(p+1e-300)).sum()/np.log(len(p))
def offcorr(R): c=np.corrcoef(R.T); return np.abs(c[np.triu_indices(12,1)]).mean()
def acorr(x,k): x=x-x.mean(); return (x[k:]*x[:-k]).mean()/x.var()
def desc(Ms):
    X=np.stack(Ms); m=X.mean(0); n=len(Ms); tot=X.var(1).mean(); res=(X-m).var(1).mean()*n/(n-1)
    return [win(np.concatenate(Ms)), 1-res/tot, np.mean([offcorr(x-m) for x in X]), np.mean([specent(x[:,k]) for x in X for k in range(12)]),np.mean([acorr((x-m)[:,k],10) for x in X for k in range(12)]),np.mean([acorr((x-m)[:,k],100) for x in X for k in range(12)])]
print(f"{'arm':12s} range500 clockshare crosscorr specent ac10 ac100 flips/step")
for a in arms: print(f"{a:12s}",np.round(desc([g(a,s,'M')[B0:] for s in range(8)]),3), round(np.mean([g(a,s,'F')[B0:].mean() for s in range(8)]),2))
r=np.random.default_rng(1); print("expected crosscorr if independent (circular shifts):", np.round(np.mean([offcorr(np.stack([np.roll((g('full',s,'M')[B0:]-np.mean([g('full',q,'M')[B0:] for q in range(8)],0))[:,k],r.integers(500,4500)) for k in range(12)],1)) for s in range(8)]),3))
# imitator: clock mean x AR(5) stability per density, fitted on seeds 0-3, compared with held-out seeds 4-7
from numpy.linalg import lstsq
tr=np.stack([g('full',s,'M')[B0:] for s in range(4)]); te=np.stack([g('full',s,'M')[B0:] for s in range(4,8)])
def basis(T,k,H=60):  # low-order harmonics of the density's own clock, time index absolute
    f=1+.12*k; t=(np.arange(T)+B0+1)*.016*f
    w=[2*np.pi*j/ (2*np.pi) for j in ()]
    fr=np.array([.024,.06,.08,.15,.25,.3,.35,.4,.5,.65,1,2,2.3,1.7,3,4]); return np.column_stack([np.ones(T)]+[fn(q*t) for q in fr for fn in (np.sin,np.cos)])
T=tr.shape[1]; p=5; P=[]
for k in range(12):
    Bk=basis(T,k); c=lstsq(np.vstack([Bk]*4),tr[:,:,k].ravel(),rcond=None)[0]; e=tr[:,:,k]-Bk@c
    L=np.concatenate([np.column_stack([x[p-1-j:T-1-j] for j in range(p)]) for x in e]); y=np.concatenate([x[p:] for x in e]); a=lstsq(L,y,rcond=None)[0]
    P.append((Bk@c,a,y-L@a))
def mim(seed):
    r=np.random.default_rng(seed); out=np.empty((T,12))
    for k,(m,a,inn) in enumerate(P):
        e=np.zeros(T+500); z=r.choice(inn,T+500)
        for n in range(p,T+500): e[n]=a@e[n-p:n][::-1]+z[n]
        out[:,k]=np.abs(m+e[500:])
    return out
mm=np.stack([mim(s) for s in range(4)])
print("\nheld-out real ",np.round(desc(list(te)),3)); print("imitator      ",np.round(desc(list(mm)),3)); print("real (train)  ",np.round(desc(list(tr)),3))
q=[.01,.1,.25,.5,.75,.9,.99]; print("quantiles real",np.round(np.quantile(te,q),2),"mimic",np.round(np.quantile(mm,q),2)); 
sk=lambda X:[np.mean(d**3)/np.mean(d**2)**1.5 for d in [np.diff(X,axis=1).ravel()]][0]; ku=lambda X:[np.mean(d**4)/np.mean(d**2)**2 for d in [np.diff(X,axis=1).ravel()]][0]
print("step-change skew/kurtosis real",round(sk(te),2),round(ku(te),1),"mimic",round(sk(mm),2),round(ku(mm),1))
print("\nDIAL: boost on during middle third; [before, during, after] flips/step ; mean stability; magnitude range")
for b in (1,2,4,8):
    F=np.mean([Z[f'boost{b}|{s}|F'] for s in range(9200,9204)],0) if f'boost{b}|9200|F' in Z else None
    S=np.mean([Z[f'boost{b}|{s}|S'].mean(1) for s in range(9200,9204)],0); seg=[slice(1000,2000),slice(2500,4000),slice(4500,6000)]
    after=S[4000:]; base=S[1000:2000].mean(); sd=S[1000:2000].std(); sm=np.convolve(after,np.ones(50)/50,'valid'); back=int(np.argmax(np.abs(sm-base)<2*sd))
    print(b,[round(F[x].mean(),2) for x in seg],[round(S[x].mean(),3) for x in seg],"steps to return after switch-off ~",back)
