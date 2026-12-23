from monitor import *
def run():
    limits=json.loads(Path('monitor.json').read_text())['thresholds']
    rng=random.Random(9002)
    timings=defaultdict(list)
    for s in SC:
        c=config(s,12110)
        _,_,path=simulate_one(s,12110,'clean')
        queue=[2.]*round(c['delay']/.01)
        original=Paired(**P)
        labels=['combined','mirror','shuffled']
        copies={k:Paired(**P) for k in labels}
        ob={k:Observer(c) for k in labels}
        filters={k:Paired(**P) for k in labels[1:]}
        filters['shuffled'].alpha=filters['shuffled'].alpha[:,[0,5,2,8,4,6,1,3,7]].copy()
        last=2.;prev=None;em=0.
        for i,(_,y,cmd) in enumerate(path.tolist()):
            t=i*.02;r=1. if t<1 else 1.2 if t<3 else .9
            tau=c['tau'] if t<2 else c.get('tau_after',c['tau'])
            d=-c.get('loss',0.) if 2<=t<3 else 0.
            cap=c['cap'];queue.extend([cmd]*2);u,v=queue.pop(0),queue.pop(0)
            raw=original.command(y,r);original.feedback(y,r,raw,cmd,.02)
            rng.shuffle(labels)
            for k in labels:
                a=time.perf_counter_ns()
                ctrl=copies[k];val=ctrl.command(y,r);act=limit(val,last,cap);ctrl.feedback(y,r,val,act,.02)
                mismatch=abs(raw-val)>1e-10 or abs(act-cmd)>1e-10
                invalid=not (0<=cmd<=cap and abs(cmd-last)<=.16000000001 and y!=prev)
                model=ob[k];z=model.observe(y)
                if k=='combined':
                    em=.9*em+.1*z;flag=abs(em)>limits['ema']
                else:flag=abs(filters[k].estimate(z))>limits[k]
                model.advance(u,tau,d);model.advance(v,tau,d)
                alarm=flag or invalid or mismatch
                elapsed=time.perf_counter_ns()-a
                assert not mismatch
                if i>=20:timings[k].append(elapsed/1000)
            last=cmd;prev=y
    data={k:np.percentile(v,[25,50,75]).tolist() for k,v in timings.items()}
    print(data);Path('combined_time.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':run()

