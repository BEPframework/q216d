"""Q216D v3 default configuration. Research checker of internal engine objects."""
from math import sin, cos, exp, isqrt
from selective_study import check,snap
from q216d_selective import U,clock_ts,mul,q,PERIOD5,ALPHA,TWO_PI_Q
C={s:q(str(s)) for s in (.012,.05,.075,.08,.125,.15,.175,.18,.2,.25,.3,.3063,.325,.4,.5,.8,1.1,1.2,1.8)}
PHI=round((1+5**.5)*U/2)
FOUR=round(12.566370614359172*U)
WEIGHT=(0,0,0,C[.3],C[.3],C[.3],C[.5],C[.5],C[.2],C[.3])
GROUP=('base','base','base','dyn','dyn','dyn','info','ent','geo','dyn')
def remember(t):
    return snap(t),t.rng.s,t.n,t.t0,tuple(d.mag for d in t.densities)

def predicted(ts,prev):
    w=ts*2
    def a(f):return mul(w,C[f])
    def s(f):return round(sin(a(f)/U)*U)
    def e(x):return round(exp(x/U)*U)
    c=round(cos(w/U)*U)
    r5=mul(c,e(-mul(mul(ALPHA,ts%PERIOD5),C[.05])))
    r6=max(0,C[1.2]+mul(C[.3],s(.25))+C[1.1]+mul(C[.2],round(cos(a(.325)/U)*U))-C[1.8]-mul(C[.15],s(.175)))
    r7=C[.5]+mul(C[.25],s(.15))
    theta=a(.075)%FOUR
    x=e(mul(C[.3063],theta))
    r8=min(mul(mul(mul(PHI,mul(C[.5],x)),x),C[.08]),2*U)
    geo=min(mul(mul(mul(PHI,C[.25]),e(mul(C[.18],theta%TWO_PI_Q))),C[.08]),C[.8])
    r9=min(4*U,mul(c,C[.3])+C[.5]+mul(C[.2],s(.2))+mul(C[.4],U+mul(C[.15],s(.125)))+geo+mul(prev,ALPHA))
    return (None,None,c,c,round(sin(w/U)*U),r5,r6,r7,r8,r9)

def aggregate(t):
    x=y=0
    for k,d in enumerate(t.densities,1):
        x+=d.re*(27720//k)
        y+=d.im*(27720//k)
    return (x+13860)//27720==t.re and (y+13860)//27720==t.im and t.mag==isqrt(t.re**2+t.im**2)

F04,F03,F1,F01,F285=map(q,['0.04','0.03','0.1','0.01','0.285'])
def escape(ts):
    a=F285+mul(F1,round(U*sin(mul(2*F04,ts)/U)))
    b=F01+mul(F01,round(U*cos(mul(2*F03,ts)/U)))
    x=y=0
    for i in range(80):
        xx,yy=mul(x,x),mul(y,y)
        if xx+yy>4*U:return i*U//80
        x,y=xx-yy+a,mul(2*x,y)+b
    return U

def verify(prior,t,strict=False):
    old,seed,n,t0,mags=prior
    new=snap(t)
    if t.n!=n+1 or t.t0!=t0 or t.t!=clock_ts(n,t0,0) or len(new)!=12:return False
    if not check(old,new,seed,'aligned',n,t0):return False
    draws=0
    for k,d in enumerate(t.densities):
        ts=clock_ts(n,t0,k)
        expected=predicted(ts,mags[k])
        fractal=None
        terms=dict(base=0,dyn=0,info=0,ent=0,geo=0)
        for j,lane in enumerate(d.dims):
            r=9-j if old[k][j][0]==1 else j+1
            value=lane.sig
            if r==1:
                if not (0<=value<=U and (80*value+79)//U*U//80==value):return False
                if strict:
                    if fractal is None:fractal=escape(ts)
                    if value!=fractal:return False
            elif abs(value-expected[r])>2:return False
            elif strict and r==5 and value!=expected[r]:
                # Resolve close R5 disagreements with the engine's reference math.
                import q216d_fixed as Q
                if value!=Q.R5(ts,Q.ReprParams()):return False
            if j!=4:
                flip=old[k][j][0]!=new[k][j][0]
                draws+=1+int(lane.stab-(2362232013 if flip else 0)<944892805)
            # The signal uses the old pole. Contribution routing uses the new pole.
            dest=9-j if new[k][j][0]==1 else j+1
            terms[GROUP[dest]]+=mul(mul(value,lane.stab),WEIGHT[dest])
        if terms!=d.terms:return False
        total=sum(terms.values())
        angle=mul(ts,C[.012])/U
        if abs(d.re-total*cos(angle))>1.01 or abs(d.im-total*sin(angle))>1.01:return False
        if d.mag!=isqrt(d.re**2+d.im**2):return False
    return t.rng.s==(seed+draws*11400714819323198485)%2**64 and aggregate(t)


