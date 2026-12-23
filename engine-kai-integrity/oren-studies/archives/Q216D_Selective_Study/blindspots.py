"""Observe the difference between snapshot visibility and aggregate changes."""
from selective_study import *
def run():
    rows=collections.defaultdict(collections.Counter)
    for s in range(4):
        t=Q.Thruster(81000+s,phase_offset=str(s*19))
        for step in range(50):
            old=snap(t);seed=t.rng.s;n=t.n;t0=t.t0
            copies=[copy.deepcopy(t) for _ in range(2)]
            t.update()
            for label,u in zip(['sign_R3_or_R4','R5_only'],copies):
                wanted={3,4} if label.startswith('sign') else {5}
                d=next((d for row in u.densities for d in row.dims if d.active_r in wanted),None)
                if d is None:continue
                def changed(ts):
                    clean=Q.Dimension.compute(d,ts)
                    d.sig=-clean if label.startswith('sign') else clean+fix(1,1000)
                    return d.sig
                d.compute=changed
                u.update()
                row=rows[label];row['trials']+=1
                row['changed_snapshot']+=snap(u)!=snap(t)
                row['changed_aggregate']+=u.mag!=t.mag
                row['detected']+=not check(old,snap(u),seed,'aligned',n,t0)
    print(rows);Path('blindspots.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':run()
