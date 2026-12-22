"""Exact endpoint calculations for arbitrary repetitions of the 27-step block."""
from experiment import Q,U,sha
import json
from pathlib import Path
q=Q.q
mul=Q.mul
R=Q.div(Q.TWO_PI_Q,q('0.15'))
P=U**2*Q.TWO_PI_G*R
noise=mul(mul(U//8-1-Q.HALF,q('0.12')),Q.NOISE_K)
rec=mul(mul(Q.GAMMA,U//4+1),Q.REC_K)
assert U+13*(noise+rec)<Q.STAB_MIN
pf=mul(Q.P_FLIP,Q.div(Q.THETA-Q.STAB_MIN,Q.THETA))
assert U//16<pf<=Q.P_FLIP<U//8
def endpoint(den,n,flip):
    ts=mul(n*Q.Thruster.DT,den.freq_mult)
    p=den.dims[0].params
    stab=Q.STAB_MIN+int(flip)*Q.DELTA_RESTORE
    sig=[Q.compute_signal(i,ts,p,0) for i in range(1,6)]
    weights=([Q.ALPHA_DYN,Q.ALPHA_GEO,Q.ALPHA_ENT,Q.ALPHA_INFO] if flip
             else [0,0,Q.ALPHA_DYN,Q.ALPHA_DYN])+[Q.ALPHA_DYN]
    T=sum(k*mul(mul(x,stab),w) for k,x,w in zip([2,2,2,2,1],sig,weights))
    s,c=Q._sincos_g(mul(ts,q('0.012')))
    x,y=[(T*a+2**27)//2**60 for a in (c,s)]
    return [*sig,T,s,c,Q.isqrt(x*x+y*y)]
out=[]
for d,n in zip(Q.Thruster(216).densities,[219,195,176,161,148,137,127,119,112,105,100,95]):
    lo=endpoint(d,n-1,False)
    hi=endpoint(d,n,True)
    for k in (1,2,1000000):
        assert lo==endpoint(d,n-1+k*P,False)
        assert hi==endpoint(d,n+k*P,True)
    assert 100*(hi[-1]-lo[-1])>111*U
    out.append(dict(density=d.level,n=n,low=lo,high=hi,gap=hi[-1]-lo[-1]))
res=dict(engine=sha,P=P,R=R,noise=noise,recovery_upper=rec,flip_threshold=pf,
         fields='R1 R2 R3 R4 R5 T sin60 cos60 magnitude',rows=out)
Path('certificate.json').write_text(json.dumps(res,indent=2))
print(P,R,noise,rec,pf,min(row['gap'] for row in out),min(row['gap'] for row in out)/U)

