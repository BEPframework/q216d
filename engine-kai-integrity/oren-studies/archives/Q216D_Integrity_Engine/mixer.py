"""Synthetic complex baseband mixer, one common oscillator per frame."""
import math,cmath,random,statistics,json,time
from collections import Counter,defaultdict
from pathlib import Path
def mix(x,a):
    z=complex(math.cos(a),math.sin(a))
    y=[v*z for v in x]
    return y,sum(y)
def norm(x,a,y,total):
    return all(abs(abs(v)-abs(w))<=1e-10 for v,w in zip(x,y))
def signed(x,a,y,total):
    return abs(sum(y)-total)<=1e-10 and abs(sum(x)*cmath.exp(1j*a)-total)<=1e-10
def moment(x):
    return sum(i*v for i,v in enumerate(x,1))
def weighted(x,a,y,total):
    return signed(x,a,y,total) and abs(moment(x)*cmath.exp(1j*a)-moment(y))<=1e-10
def repeat(x,a,y,total):
    return mix(x,a)==(y,total)
def run():
    rng=random.Random(100039)
    methods=[norm,signed,weighted,repeat]
    costs=defaultdict(list)
    rows=defaultdict(Counter)
    for frame in range(2000):
        x=[complex(rng.uniform(-1,1),rng.uniform(-1,1)) for _ in range(96)]
        a=rng.uniform(-math.pi,math.pi)
        y,total=mix(x,a)
        rng.shuffle(methods)
        for fn in methods:
            start=time.perf_counter_ns()
            ok=fn(x,a,y,total)
            costs[fn.__name__].append((time.perf_counter_ns()-start)/1000)
            assert ok
        def score(label,z,t,angle=a):
            r=rows[label]
            r['attempts']+=1
            r['total_changed_above_tolerance']+=abs(t-total)>1e-10
            for fn in methods:r[fn.__name__]+=not fn(x,angle,z,t)
        score('clean',y,total)
        score('phase',*mix(x,a+.001))
        score('shared_phase',*mix(x,a+.001),angle=a+.001)
        score('total_only',y,total+.001)
        i,j=rng.sample(range(96),2)
        for label in ('sign','swap','opposite','balanced_three'):
            z=y.copy()
            if label=='sign':z[i]=-z[i]
            elif label=='swap':z[i],z[j]=z[j],z[i]
            elif label=='opposite':z[i]+=.001;z[j]-=.001
            else:
                b=rng.randrange(94)
                for k,v in enumerate([.001,-.002,.001]):z[b+k]+=v
            score(label,z,sum(z))
    result=dict(counts=rows,median_us={k:statistics.median(v) for k,v in costs.items()})
    print(result)
    Path('mixer.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':run()

