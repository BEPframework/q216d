import copy, random, statistics, json, sys, hashlib
from time import perf_counter_ns as clock
from collections import Counter,defaultdict
from pathlib import Path
import q216d_fixed as Q
from integrity import *

def baseline(p,t):
    return check(p[0],snap(t),p[1],"aligned",p[2],p[3])
def public(t):
    return (t.re,t.im,t.mag)
def results(t):
    return (snap(t),public(t),t.rng.s,tuple((tuple(l.sig for l in d.dims),d.re,d.im,d.mag,tuple(sorted(d.terms.items()))) for d in t.densities))
def measure():
    rng=random.Random(98411)
    rows=defaultdict(Counter)
    timings=defaultdict(list)
    def trial(kind,u,p):
        r=rows[kind];r['attempts']+=1
        r['snapshot_changed']+=snap(u)!=reference[0]
        r['magnitude_changed']+=u.mag!=reference[1][2]
        r['observables_changed']+=reference!=results(u)
        r['baseline']+=not baseline(p,u)
        r['final_only']+=not aggregate(u)
        r['signed']+=not verify(p,u)
        r['strict']+=not verify(p,u,True)
    for i,off in enumerate([0,3,11,19,29,47,103,1000,10000,100000,1000000,73]):
        t=Q.Thruster(67200+i,phase_offset=str(off))
        for step in range(100):
            p=remember(t)
            if step%4==0:
                bad={}
                for name,reps in [('sign',{3,4}),('observer',{5}),('fractal',{1}),('other',{6,8,9}),('tiny_R5',{5})]:
                    u=copy.deepcopy(t)
                    choices=[l for d in u.densities for l in d.dims if l.active_r in reps]
                    if not choices:continue
                    l=rng.choice(choices)
                    def compute(ts,l=l,name=name):
                        v=Q.Dimension.compute(l,ts)
                        if name=='sign':v=-v
                        elif name=='fractal':v=U if v!=U else 79*U//80
                        elif name=='tiny_R5':v+=1
                        else:v+=q('0.001')
                        l.sig=v
                        return v
                    l.compute=compute
                    u.update()
                    bad[name]=u
                u=copy.deepcopy(t)
                u.rng.s^=1
                badseed=remember(u)
                u.update()
            t.update()
            reference=results(t)
            trial('clean',t,p)
            assert verify(p,t,True),(off,step)
            if step%4:continue
            for name,obj in bad.items():trial(name,obj,p)
            trial('wrong_seed',u,p)
            trial('shared_seed',u,badseed)
            for name,target,key in [('final_mag',t,'mag'),('density_re',rng.choice(t.densities),'re'),('rng_after',t.rng,'s')]:
                old=getattr(target,key)
                setattr(target,key,old+100)
                trial(name,t,p)
                setattr(target,key,old)
            d=rng.choice(t.densities)
            d.terms['dyn']+=100
            trial('term',t,p)
            d.terms['dyn']-=100
    print(dict(rows),flush=True)
    for i in range(8):
        t=Q.Thruster(72100+i);ref=Q.Thruster(72100+i)
        for step in range(150):
            p=remember(t)
            t.update()
            modes=['baseline','signed','strict','repeat','final_only']
            rng.shuffle(modes)
            for m in modes:
                a=clock()
                if m=='repeat':ref.update();ok=True
                elif m=='baseline':ok=baseline(p,t)
                elif m=='final_only':ok=aggregate(t)
                else:ok=verify(p,t,m=='strict')
                timings[m].append((clock()-a)/1000)
                assert ok,(i,step,m)
            assert results(t)==results(ref)
    data=dict(python=sys.version,sha256=hashlib.sha256(Path('q216d_fixed.py').read_bytes()).hexdigest(),counts=rows,median_us={m:statistics.median(x) for m,x in timings.items()})
    print(data['median_us'])
    Path('integrity.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':measure()


