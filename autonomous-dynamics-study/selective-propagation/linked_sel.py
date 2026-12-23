import ctypes, os, numpy as np, q216d_fixed as Q
L=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),"libsel.so")); I=lambda a:np.ascontiguousarray(a,np.int64); P=lambda a:a.ctypes.data_as(ctypes.c_void_p) if a is not None else None
C=I([Q.THETA,Q.P_FLIP,Q.GAMMA,Q.DELTA_RESTORE,Q.BETA,Q.DRAIN_CAP,Q.NOISE_K,Q.BOOST_K,Q.REC_K,Q.STAB_MIN,Q.q("0.12"),Q.THETA5_V3,Q.LOW_V3,Q.ALPHA_DYN,Q.ALPHA_INFO,Q.ALPHA_ENT,Q.ALPHA_GEO,Q.C["0.15"],Q.C["4.0"],Q.q("0.85"),Q.q("0.15")])
PAIRS=np.array(Q.PAIRS,np.int32)
def tables(offset,T):
    p=Q.ReprParams().scaled(Q.ONE); tab=np.zeros((T,12,10),np.int64); rot=np.zeros((T,12,2),np.int64); t0=Q.q(offset); dt=Q.mul(Q.Thruster.DT,Q.q("1.0"))
    fm=[Q._qd(Q.Decimal(1)+k*Q.Decimal("0.12")) for k in range(12)]
    for n in range(T):
        for k in range(12):
            ts=Q.mul(t0+(n+1)*dt,fm[k])
            for r in range(1,9): tab[n,k,r]=Q.compute_signal(r,ts,p)
            tab[n,k,9]=Q.R9(ts,p,0); s,c=Q._sincos_g(Q.mul(ts,Q.q("0.012"))); rot[n,k]=(c,s)
    return tab,rot
def graph(kind,rng=None):
    ring=[(k,(k+1)%12) for k in range(12)]; mir=[(k,11-k) for k in range(6)]
    def matching(n,bad):
        while True:
            x=rng.permutation(12)[:2*n]; e=[tuple(sorted(map(int,y))) for y in x.reshape(-1,2)]
            if not any(y in bad for y in e): return e
    rs={tuple(sorted(e)) for e in ring}; ms={tuple(sorted(e)) for e in mir}
    if kind=="none": E=[]
    elif kind=="ring": E=ring
    elif kind=="mirror": E=mir
    elif kind=="randpair": E=matching(6,ms)
    elif kind=="ring+mirror": E=ring+[e for e in mir if tuple(sorted(e)) not in rs]
    elif kind=="ring+rand": E=ring+matching(4,rs|ms)
    A=[sorted({b for a,b in E if a==k}|{a for a,b in E if b==k}) for k in range(12)]
    D=np.full((12,12),99)
    for s in range(12):
        D[s,s]=0; f=[s]
        while f:
            x=f.pop(0)
            for y in A[x]:
                if D[s,y]==99: D[s,y]=D[s,x]+1; f.append(y)
    nb=np.zeros((12,3),np.int32)
    for k,a in enumerate(A): nb[k,:len(a)]=a
    return nb,np.array([len(a) for a in A],np.int32),D
def sim(tab,rot,G,g,seed,sys=0,sw=1,rest=1,matched=1,gate=0,perm=None,w=(1.,1.),k0=-1,t0=0,t1=0,b=0,drain=0.,lin=None,pairs=PAIRS,obs=False,mask=0,tau=0.,ws=None):
    T=len(tab); S=np.empty((T,12)); M=np.empty((T,12)); O=np.empty((T,12),np.int32) if obs else None
    perm=np.ascontiguousarray(np.arange(12) if perm is None else perm,np.int32); u=ctypes.c_uint64; q=ctypes.c_int64
    ln=np.array(lin,float) if lin is not None else None
    L.run(sys,T,P(tab),P(rot),P(C),P(pairs),sw,rest,u(seed),matched,P(G[0]),P(G[1]),q(int(g)),gate,P(perm),q(int(w[0]*Q.ONE)),q(int(w[1]*Q.ONE)),k0,t0,t1,q(int(b*Q.ONE)),ctypes.c_double(drain),P(ln),int(mask),q(int(tau*Q.ONE)),P(ws if ws is not None else np.zeros(2)),P(S),P(M),P(O))
    return (S,M,O) if obs else (S,M)
