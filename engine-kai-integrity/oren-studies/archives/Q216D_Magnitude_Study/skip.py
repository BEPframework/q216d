"""Integer witness checker for Q216D fixed-point v3. No trajectory edits or long simulation.
python skip.py path/to/q216d_fixed.py [number_of_random_targets]
The optional angle search uses a short approximation. Acceptance is all integer arithmetic.
"""
import hashlib,importlib.util,math,random,json,sys
from pathlib import Path
from math import isqrt,gcd
if not __debug__:raise RuntimeError("Enable assertions")
p=Path(sys.argv[1])
sha=hashlib.sha256(p.read_bytes()).hexdigest()
assert sha=='b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b'
spec=importlib.util.spec_from_file_location('engine',p)
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
U,G=Q.ONE,Q.GONE
D,A,M=Q.Thruster.DT,Q.q('0.012'),Q.PI_G
assert (U,G,D,A,M)==(2**32,2**60,68719477,51539608,3622009729038561421)
assert Q.TWO_PI_G==2*M and gcd(A,M)==1
L=2*U*pow(A,-1,M)%M
points=sorted(h*L%M for h in range(64))
gap=max(b-a for a,b in zip(points,points[1:]+[M]))
assert 16*gap<M
th=Q.Thruster(216)
freq=[d.freq_mult for d in th.densities]
B=[((1<<27)*A*D*f)%M for f in freq]
assert all(gcd(b,M)==1 for b in B)
inverses=[pow(b,-1,M) for b in B]
P=M*U**2
stepsForR5=Q.div(Q.TWO_PI_Q,Q.q('0.15'))
assert Q.mul(Q.mul(Q.q('0.15'),stepsForR5),Q.C['0.05'])*(1<<28)<Q.LN2_G
assert Q.mul(Q.mul(U//4,Q.STAB_MIN),Q.ALPHA_DYN)>6000000
assert 2*(72*6)**2<(100*7)**2
assert (Q.HALF_PI_G//2)*100<79*G
# Bound the exponential series at the largest reduced input.
term=summ=G
ii=1
while term:
    term=((term*(Q.LN2_G-1))>>60)//ii
    summ+=term
    ii+=1
assert summ<=2*G
cc=Q.C
max6=cc['1.2']+cc['0.3']+cc['1.1']+cc['0.2']-cc['1.8']+cc['0.15']
caps=[Q.mul(4*U,Q.ALPHA_DYN),Q.mul(2*U,Q.ALPHA_GEO),Q.mul(U,Q.ALPHA_ENT),Q.mul(max6,Q.ALPHA_INFO)]
assert 2*sum(caps)+Q.ALPHA_DYN < 6*U
def norm(t,s,c):
    x=Q._to_q(t*c)>>32;y=Q._to_q(t*s)>>32
    assert x==(t*c+2**27)//G and y==(t*s+2**27)//G
    return isqrt(x*x+y*y)
def witness(m,all_rows=False):
    assert 0<=m<7*U
    N=max(m+1,1000001)
    q=isqrt(2*N*N)-2
    # choose a number of the same parity as q within one of the desired difference
    f=isqrt(32*N*N-(4*q+7)**2)//4
    d=f+((q-f)%2)
    # asin(x) ~ x + x^3/6 for x=d/(sqrt(2) N). Used only to find j.
    root=isqrt(2*N*N*G*G)
    z=d*G*G//root
    j0=(M//4-z-z**3//(6*G*G))//2
    j=next(v for v in range(j0,j0+64) if M<=32*(v*L%M)<=3*M)
    h=j*L%M
    assert 0<2*j<Q.HALF_PI_G//2
    # Build a real step index for the first density, or for all twelve.
    steps=[]
    for i in range(12 if all_rows else 1):
        k=j*inverses[i]%M
        assert 0<k<M
        n=k*U**2
        steps.append(n)
        for t in ([n,n+P] if all_rows else [n]):
            ts=Q.mul(t*D,freq[i])
            phase=Q.mul(ts,A)
            assert (phase<<28)%(2*M)==2*j
            assert (Q.mul(ts,2*U)<<28)%(2*M)==2*h
            s,c=Q._sincos_g(phase)
            assert 70*G<100*min(s,c) and 100*max(s,c)<72*G
            if all_rows:
                params=th.densities[i].dims[0].params
                signals=[Q.compute_signal(r,ts,params,0) for r in range(1,10)]
                assert min(signals)>=0 and signals[4]>=U//4
                assert norm(6000000,s,c)>1000000
    for coeff,a in [(c,(q+d)//2),(s,(q-d)//2)]:
        assert 87*G<100*(N*coeff-a*G)<88*G
    below,above=norm(N,s,c),norm(N+1,s,c)
    assert below<N-1 and above>=N
    return dict(target=m,N=N,j=j,h=h,below=below,above=above,step_by_density=steps)
if __name__=='__main__':
    rng=random.Random(216)
    samples=int(sys.argv[2]) if len(sys.argv)>2 else 25000
    selected=[0,1,999999,1000000,1000001,2**30,2**32,6924003044,7*U-2,7*U-1]
    records=[witness(m,True) for m in selected]
    for _ in range(samples):witness(rng.randrange(1000000,7*U))
    result=dict(sha=sha,clock_multiple=P,L=L,largest_gap=gap,frequency=freq,coefficients=B,random_trials=samples,examples=records)
    Path('certificates.json').write_text(json.dumps(result,indent=2))
    print('PASS',samples,'random targets plus',len(records),'targets across all densities')
    print(L,gap,records[6])

