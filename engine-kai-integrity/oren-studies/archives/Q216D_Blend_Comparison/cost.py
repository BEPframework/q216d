from uncertainty import *
import time,statistics
def timings():
    chooser=random.Random(343)
    costs={k:[] for k in ['ema','fast','mid','slow','mirror','shuffled']}
    order=list(costs)
    for s in m.SC:
        cfg=m.config(s,450)
        obs={k:m.Observer(cfg) for k in costs}
        state=dict.fromkeys(costs,None)
        bank={k:m.Paired(**m.P) for k in ['mirror','shuffled']}
        bank['shuffled'].alpha=bank['shuffled'].alpha[:,perm].copy()
        _,_,path=m.simulate_one(s,450,'clean')
        hist=[2.]*round(cfg['delay']/.01)
        for i,(_,y,cmd) in enumerate(path.tolist()):
            hist.extend([cmd,cmd]);u=hist.pop(0);v=hist.pop(0)
            tau=cfg['tau'] if i<100 else cfg.get('tau_after',cfg['tau'])
            d=-cfg.get('loss',0.) if 100<=i<150 else 0.
            chooser.shuffle(order)
            for k in order:
                start=time.perf_counter_ns()
                o=obs[k];z=o.observe(y)
                if k in bank:score=abs(bank[k].estimate(z))
                elif k=='ema':
                    state[k]=.9*(state[k] or 0.)+.1*z
                    score=abs(state[k])
                else:
                    alpha=.5 if k=='fast' else .1 if k=='mid' else .02
                    state[k]=z if state[k] is None else state[k]+alpha*(z-state[k])
                    score=abs(.75*z+.25*state[k])
                o.advance(u,tau,d);o.advance(v,tau,d)
                dt=time.perf_counter_ns()-start
                if i>=20:costs[k].append(dt/1000)
    result={k:np.percentile(v,[25,50,75]).tolist() for k,v in costs.items()}
    Path('cost.json').write_text(json.dumps(result,indent=2));print(result)
if __name__=='__main__':timings()

