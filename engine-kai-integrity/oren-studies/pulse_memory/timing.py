"""python pulse.py path/to/q216d_fixed.py"""
import numpy as np, hashlib, importlib.util, sys, math
from pathlib import Path
if not __debug__: raise RuntimeError('Enable assertions')
path=Path(sys.argv[1])
assert hashlib.sha256(path.read_bytes()).hexdigest()=='b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b'
spec=importlib.util.spec_from_file_location('engine',path)
Q=importlib.util.module_from_spec(spec)
spec.loader.exec_module(Q)
U=Q.ONE
L=np.array([1,2,3,4,6,7,8,9])
arms=['mirror','fixed','shuffled','reset']
lags=[0,1,5,10,20,40,80,120]
N=4096
def mul(a,b):
    # Split the signed product so neither partial product overflows.
    hi=(a>>16)*b
    return (hi+((((a&65535)*b)+(1<<31))>>16))>>16
wt=np.array([0,0,0,Q.ALPHA_DYN,Q.ALPHA_DYN,Q.ALPHA_DYN,Q.ALPHA_INFO,Q.ALPHA_ENT,Q.ALPHA_GEO,Q.ALPHA_DYN])
def step(s,p,m,arm,draw,n,pulse):
    ts=n*Q.Thruster.DT
    other=np.array([7,6,9,8,2,1,4,3]) if arm=='shuffled' else 10-L
    if arm!='reset':
        table=np.array([0]+[Q.compute_signal(i,ts,params,0) for i in range(1,10)])
        r=np.where(p,other,L)
        sig=table[r]
        sig=np.where(r==9,np.minimum(4*U,table[9]+mul(m[:,None],Q.C['0.15'])),sig)
        drain=np.minimum(mul(abs(sig),Q.BETA),Q.DRAIN_CAP)
    else: drain=Q.q('0.022')
    noise=mul(mul(draw[:,:,0]-Q.HALF,Q.q('0.12')),Q.NOISE_K)
    rec=mul(mul(Q.GAMMA,s-mul(s,s)),Q.REC_K)
    s=np.clip(s-drain+noise+rec+pulse,Q.STAB_MIN,U)
    prob=mul(Q.P_FLIP,((np.maximum(Q.THETA-s,0)<<32)+Q.THETA//2)//Q.THETA)
    flip=draw[:,:,1]<prob
    s+=flip*Q.DELTA_RESTORE
    if arm in ('mirror','shuffled'): p=p^flip
    if arm!='reset':
        mean=(s.sum(axis=1)+4)//8
        total=mul(mul(sig,s),wt[np.where(p,other,L)]).sum(axis=1)+mul(mul(table[5],mean),Q.ALPHA_DYN)
        sn,cs=Q._sincos_g(Q.mul(ts,Q.q('0.012')))
        m=np.array([math.isqrt(((v*cs+2**27)>>60)**2+((v*sn+2**27)>>60)**2) for v in total.tolist()])
    return s,p,m
tick=int(sys.argv[2])
params=Q.ReprParams()
def simulate(arm):
    rng=np.random.Generator(np.random.PCG64(2161205+tick))
    draws=lambda shape:rng.integers(0,U,shape,dtype=np.int64)
    s=Q.q('0.85')+mul(draws((N,8)),Q.q('0.15'))
    p=np.zeros_like(s,dtype=bool)
    m=np.zeros(N,dtype=np.int64)
    out=[]
    if arm!='reset':
        ref=Q.Thruster(0).densities[0]
        for j,d in enumerate([d for d in ref.dims if d.idx!=4]): d.stab=int(s[0,j])
        if arm=='shuffled': Q.PAIRS=[(i+1,k) for i,k in enumerate([7,6,9,8,5,2,1,4,3])]
        if arm=='fixed': Q.PAIRS=[(i,i) for i in range(1,10)]
    for n in range(1,tick+121):
        draw=draws((N,8,2))
        boost=0
        if n==tick:
            s,p,m=[np.concatenate([x,x]) for x in (s,p,m)]
            boost=np.repeat([0,Q.mul(20*U,Q.BOOST_K)],N)[:,None]
        if n>=tick: draw=np.concatenate([draw,draw])
        s,p,m=step(s,p,m,arm,draw,n,boost)
        if arm!='reset':
            # Compare one pulsed and one unpulsed path against source methods.
            if n==tick:
                import copy
                twin=copy.deepcopy(ref)
            for index,den in ([(0,ref),(N,twin)] if n>=tick else [(0,ref)]):
                lanes=[d for d in den.dims if d.idx!=4]
                for j,d in enumerate(lanes):
                    d.rng=type('Stream',(),{'random':staticmethod(iter(draw[index,j].tolist()).__next__)})()
                den.update(n*Q.Thruster.DT,20*U if index==N and n==tick else 0)
                assert [d.stab for d in lanes]==s[index].tolist() and m[index]==den.mag,(arm,n,index)
                if arm!='fixed': assert [d.state for d in lanes]==p[index].tolist()
        if n-tick in lags: out.append(np.column_stack([s,p]))
    Q.PAIRS=[(i,10-i) for i in range(1,10)]
    print('finished',arm,flush=True)
    return np.array(out).reshape(len(lags),2,N,16)
np.savez_compressed('states.npz',**{arm:simulate(arm) for arm in arms})

