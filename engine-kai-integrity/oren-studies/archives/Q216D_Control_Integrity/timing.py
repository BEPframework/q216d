from monitor import *
def time_checks():
    rng=random.Random(72631)
    measures=defaultdict(list)
    for s in SC:
        c=config(s,18120)
        q=[2.]*round(c['delay']/.01)
        _,_,path=simulate_one(s,18120,'clean')
        ctrls={k:Paired(**P) for k in ['duplicate','mirror','shuffled','fixed','primary']}
        ctrls['fixed'].switching=False
        sh=ctrls['shuffled'];sh.alpha=sh.alpha[:,[0,5,2,8,4,6,1,3,7]].copy()
        obs={k:Observer(c) for k in names if k not in ['range','assertion','duplicate']}
        last=2.;em=up=dn=0.;prev=None
        order=names+['primary']
        for i,(_,y,cmd) in enumerate(path.tolist()):
            t=i*.02;r=1. if t<1 else 1.2 if t<3 else .9
            tau=c['tau'] if t<2 else c.get('tau_after',c['tau'])
            d=-c.get('loss',0.) if 2<=t<3 else 0.
            cap=c['cap'];q.extend([cmd]*2);u,v=q.pop(0),q.pop(0)
            rng.shuffle(order)
            rawcheck={}
            for key in order:
                start=time.perf_counter_ns()
                if key in ('duplicate','primary'):
                    b=ctrls[key];raw=b.command(y,r);out=limit(raw,last,cap);b.feedback(y,r,raw,out,.02)
                    if key=='duplicate':score=abs(out-cmd)
                    rawcheck[key]=raw
                elif key=='range':score=abs(y-r)
                elif key=='assertion':score=float(not (0<=cmd<=cap and abs(cmd-last)<=.16000000001 and y!=prev))
                else:
                    ob=obs[key];z=ob.observe(y)
                    if key=='innovation':score=abs(z)
                    elif key=='ema':em=.9*em+.1*z;score=abs(em)
                    elif key=='cusum':up=max(0.,up+z-.5);dn=max(0.,dn-z-.5);score=max(up,dn)
                    else:score=abs(ctrls[key].estimate(z))
                    ob.advance(u,tau,d);ob.advance(v,tau,d)
                ns=time.perf_counter_ns()-start
                if i>=20:measures[key].append(ns/1000)
            assert rawcheck['primary']==rawcheck['duplicate']
            last=cmd;prev=y
    data={k:np.percentile(v,[25,50,75]).tolist() for k,v in measures.items()}
    print(data);Path('timing.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':time_checks()

