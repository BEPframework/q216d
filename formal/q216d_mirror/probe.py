"""Offline default-v3 check. Supply the untouched December q216d_fixed.py."""
from pathlib import Path
import hashlib, importlib.util,sys,json,copy
from collections import Counter
if not __debug__:raise RuntimeError('Run with assertions enabled')
p=Path(sys.argv[1]);sha=hashlib.sha256(p.read_bytes()).hexdigest()
assert sha=='b9c88e078e8d0b1828fb6c7312f7b19dce79bc815b9f2a91cdd50d937c855c9b'
spec=importlib.util.spec_from_file_location('engine',p)
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
U=Q.ONE;P=Q.ReprParams();dt=Q.Thruster.DT
assert Q.C['0.15']==644245094
# Exact upper bound on exp for a reduced Q60 residual r < LN2_G.
r=Q.LN2_G-1
i=1;term=s=Q.GONE
while term:
    term=((term*r)>>60)//i;s+=term;i+=1
assert s<=2*Q.GONE
assert Q.mul(Q.C['0.18'],Q.TWO_PI_Q)<<28 < 2*Q.LN2_G
def mul(a,b):return Q.mul(a,b)
def c(k):return Q.C[k]
g=mul(mul(mul(Q.PHI_Q,c('0.25')),4*U),c('0.08'))
upper=c('0.3')+c('0.5')+c('0.2')+mul(c('0.4'),U+c('0.15'))+g
lower=-c('0.3')+c('0.5')-c('0.2')+mul(c('0.4'),U-c('0.15'))
assert 0<lower<=upper<=6871947674
r9=upper+mul(7*U,c('0.15'))
r6=c('1.2')+c('0.3')+c('1.1')+c('0.2')-c('1.8')+c('0.15')
caps=[mul(r9,Q.ALPHA_DYN),mul(2*U,Q.ALPHA_GEO),mul(U,Q.ALPHA_ENT),mul(r6,Q.ALPHA_INFO),Q.ALPHA_DYN]
total=2*sum(caps[:4])+caps[-1]
assert total<49*U//10 and 2*(total+1)**2<(7*U)**2
# Clock period in steps. All upstream Q32 products translate by multiples of the sine and modulo periods.
period=U**3*Q.TWO_PI_G*Q.FOUR_PI_Q*Q.TWO_PI_Q*Q.div(Q.TWO_PI_Q,c('0.15'))
def probe(n,m):return Q.R9(n*dt,P,m)
hi=probe(12960,0);lo=probe(18360,7*U)
assert hi>lo
for n in (12960,18360):
    for m in (0,7*U):
        assert probe(n,m)==probe(n+period,m)==probe(n+2*period,m)
observer=[]
for n in (1,98):
    v=Q.R5(n*dt,P)
    assert v==Q.R5((n+period)*dt,P)==Q.R5((n+2*period)*dt,P)
    observer.append([n,v,Q.mul(Q.mul(v,Q.STAB_MIN),Q.ALPHA_DYN)])
assert observer==[[1,4292253359,25753520],[98,-4244687928,-25468128]]
# Adjacent feedback values at a copied checkpoint. Only mag is altered.
def branch(row,clock,m):
    z=copy.deepcopy(row);z.mag=m;z.update(clock)
    return [z.mag, z.dims[0].rng.s,[d.trit() for d in z.dims]]
def search(t):
    row=t.densities[0];clock=(t.n+1)*dt
    if all(row.dims[i].active_r!=9 for i in [0,8]):return
    a,b=0,2*U
    x=branch(row,clock,a);y=branch(row,clock,b)
    if x[1:]==y[1:]:return
    while b-a>1:
        h=(a+b)//2;z=branch(row,clock,h)
        if z[1:]==x[1:]:a,x=h,z
        else:b,y=h,z
    if abs(x[0]-y[0])<U//100:return
    return dict(seed=216,step=t.n+1,density=1,actual_prior=row.mag,inputs=[a,b],outputs=[x[0],y[0]],difference=abs(x[0]-y[0]),trits=[x[2],y[2]],rng_after=[x[1],y[1]])
counts=Counter();maxmag=maxsig=0;witness=None
for seed in range(216,220):
    t=Q.Thruster(seed,engine='v3')
    for step in range(1,1001):
        if seed==216 and witness is None:witness=search(t)
        old=[(d.mag,[l.active_r for l in d.dims]) for d in t.densities]
        t.update()
        for row,(m,reps) in zip(t.densities,old):
            counts['density_steps']+=1
            maxmag=max(maxmag,row.mag)
            assert 0<=row.mag<=7*U
            assert abs(sum(row.terms.values()))<=total
            for d,rep in zip(row.dims,reps):
                if rep==9:
                    counts['active_R9']+=1
                    assert d.psi_prev==m
                    assert lower<=d.sig<=r9<4*U
                    maxsig=max(maxsig,d.sig)
                    counts['routed_to_R9' if d.active_r==9 else 'routed_to_R1']+=1
data=dict(engine_sha=sha,unit=U,base_bounds=[lower,upper],max_R9=r9,per_lane_caps=caps,total_cap=total,period_multiple=period,probe_high_min=hi,probe_low_max=lo,probe_gap=hi-lo,counts=counts,max_observed_mag=maxmag,max_observed_R9=maxsig,adjacent=witness)
data['R5_witnesses']=observer
print(json.dumps(data,indent=2))
Path('results.json').write_text(json.dumps(data,indent=2))

