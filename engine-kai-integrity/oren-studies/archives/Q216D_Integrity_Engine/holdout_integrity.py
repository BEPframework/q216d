"""Separate seed experiment. Anchor is simulated in local memory only."""
from integrity import *
import q216d_fixed as Q
import json,random,copy
from pathlib import Path
from collections import Counter,defaultdict

def advance(anchor,old,new):
    # Each regular lane consumes one noise draw and possibly one flip draw.
    extra=sum(v-(q('0.55') if x!=y else 0)<q('0.22')
              for a,b in zip(old,new) for j,((x,_),(y,v)) in enumerate(zip(a,b)) if j!=4)
    return (anchor+(96+extra)*0x9E3779B97F4A7C15)%(1<<64)
def run():
    counts=defaultdict(Counter)
    rng=random.Random(70010)
    for i in range(6):
        t=Q.Thruster(99801+i,phase_offset=str(121*i+13))
        anchor=t.rng.s
        for step in range(100):
            p=remember(t)
            assert anchor==p[1]
            case=['R1','R5_unit','sign','common','common_anchor'][step%5]
            u=copy.deepcopy(t)
            other=anchor
            if case.startswith('common'):
                u.rng.s^=1<<rng.randrange(64)
                if case=='common_anchor':other=u.rng.s
            else:
                reps={'R1':{1},'R5_unit':{5},'sign':{3,4}}[case]
                opts=[d for row in u.densities for d in row.dims if d.active_r in reps]
                assert opts
                lane=rng.choice(opts)
                def change(ts):
                    v=Q.Dimension.compute(lane,ts)
                    if case=='sign':v=-v
                    if case=='R1':
                        level=(80*v+U-1)//U
                        v=(level-1 if level else 1)*U//80
                    if case=='R5_unit':v-=1
                    lane.sig=v
                    return v
                lane.compute=change
            pp=remember(u)
            u.update()
            t.update()
            for name,obj,prior,record in [('clean',t,p,anchor),(case,u,pp,other)]:
                r=counts[name]
                r['attempts']+=1
                r['magnitude_changed']+=obj.mag!=t.mag
                r['signed']+=not verify(prior,obj)
                ok=verify(prior,obj,True)
                r['strict']+=not ok
                r['anchored_strict']+=record!=prior[1] or not ok
            anchor=advance(anchor,p[0],snap(t))
            assert anchor==t.rng.s
    print(counts)
    Path('holdout_integrity.json').write_text(json.dumps(counts,indent=2))
if __name__=='__main__':run()

