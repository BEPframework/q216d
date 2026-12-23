"""Offline simulation only. Default run regenerates the results and trajectory scores."""
import math, random, statistics, json, csv, sys, time, hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from controllers import Paired
from plant import exact_step,simulate
P=json.loads(Path('selected.json').read_text())['Paired']['parameters']
SC=json.loads(Path('protocol.json').read_text())['scenarios']
names=['range','assertion','duplicate','innovation','ema','cusum','mirror','shuffled','fixed']
faults=['clean','sensor_ramp','sensor_stuck','power_fade','command_drift']
def config(s,seed):
    c=dict(tau=.5,delay=.04,lag=.08,noise=.015,loss=0.,cap=4.,seed=seed)
    c.update(SC[s]);return c
def limit(x,last,cap):
    return max(0.,min(cap,max(last-.16,min(last+.16,max(0.,min(cap,x))))))
class Observer:
    def __init__(self,c):
        self.w=1.;self.p=2.;self.v=0.;self.c=c
    def observe(self,y):
        r=self.c['noise']**2
        z=(y-self.w)/math.sqrt(self.v+r)
        self.w+=self.v/(self.v+r)*(y-self.w)
        self.v*=r/(self.v+r)
        return z
    def advance(self,u,tau,d):
        self.w,self.p=exact_step(self.w,self.p,u,d,tau,self.c['lag'],.01)
        self.v=self.v*math.exp(-.02/tau)+.000001
def simulate_one(s,seed,fault,validate=False):
    c=config(s,seed);rng=random.Random(seed)
    main,dup,bank,shuf=[Paired(**P) for _ in range(4)]
    shuf.alpha=shuf.alpha[:,[0,5,2,8,4,6,1,3,7]].copy()
    model=Observer(c)
    w,p,last,other,em,up,dn=1.,2.,2.,2.,0.,0.,0.
    q=[2.]*round(c['delay']/.01)
    cap=c['cap'];start=75+seed%40
    data=[];traj=[];prev=None
    for k in range(600):
        t=k*.01
        tau=c['tau'] if t<2 else c.get('tau_after',c['tau'])
        d=-c.get('loss',0.) if 2<=t<3 else 0.
        if k%2==0:
            i=k//2;r=1. if t<1 else 1.2 if t<3 else .9
            level=max(0.,min(1.,(i-start+1)/100))
            y=w+c['noise']*rng.gauss(0,1)
            if fault=='sensor_ramp':y+=.12*level
            if fault=='sensor_stuck' and i>=start:y=prev
            raw=main.command(y,r)
            if fault=='command_drift':raw+=.5*level
            cmd=limit(raw,last,cap);main.feedback(y,r,raw,cmd,.02)
            raw2=dup.command(y,r);other=limit(raw2,other,cap);dup.feedback(y,r,raw2,other,.02)
            inv=float(not (0<=cmd<=cap and abs(cmd-last)<=.16000000001 and y!=prev))
            z=model.observe(y)
            em=.9*em+.1*z
            up=max(0.,up+z-.5);dn=max(0.,dn-z-.5)
            a=bank.estimate(z);b=shuf.estimate(z);fixed=.75*z+.25*float(bank.bank.mean())
            data.append([abs(y-r),inv,float(abs(raw-raw2)>1e-10 or abs(other-cmd)>1e-10),abs(z),abs(em),max(up,dn),abs(a),abs(b),abs(fixed)])
            prev=y;last=cmd;traj.append((w,y,cmd))
        q.append(last);u=q.pop(0)
        model.advance(u,tau,d)
        actual=u*(1-.22*level) if fault=='power_fade' else u
        w,p=exact_step(w,p,actual,d,tau,c['lag'],.01)
    if validate:
        _,ref=simulate(c,controller_factory=lambda:Paired(**P))
        assert np.array_equal(traj,[(v['W'],v['measurement'],v['command']) for v in ref[::2]])
    return np.array(data),start,np.array(traj)
def run():
    train=[];trials=[]
    for j,s in enumerate(SC):
        for i in range(10):
            a,start,_=simulate_one(s,1000+100*j+i,'clean',i==0)
            train.append(a.max(axis=0))
    threshold=np.max(train,axis=0);threshold[1:3]=.5
    print('frozen',threshold,flush=True)
    for j,s in enumerate(SC):
        for i in range(12):
            seed=2831+67*j+i
            for fault in faults:
                a,start,path=simulate_one(s,seed,fault)
                if fault=='clean':ref=path
                assert np.array_equal(ref[:start],path[:start])
                delta=abs(path-ref).max(axis=0)
                row=dict(scenario=s,seed=seed,fault=fault,start=start,max_W_change=delta[0],max_command_change=delta[2])
                for ix,name in enumerate(names):
                    alarms=np.flatnonzero(a[:,ix]>threshold[ix])
                    row[name]=int(alarms[0]-start) if len(alarms) else None
                trials.append(row)
        print(s,flush=True)
    with open('episodes.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=trials[0].keys());writer.writeheader();writer.writerows(trials)
    summary={}
    for fault in faults:
        rows=[r for r in trials if r['fault']==fault]
        tab={}
        for name in names:
            delays=[r[name] for r in rows if r[name]!=None]
            valid=[v for v in delays if v>=0]
            tab[name]=dict(alarms=len(delays),early=len(delays)-len(valid),post=len(valid),by_1s=sum(v<=50 for v in valid),median_seconds_if_detected=statistics.median(valid)*.02 if valid else None)
        summary[fault]=tab
        print(fault,[v['alarms'] if fault=='clean' else v['post'] for v in tab.values()],flush=True)
    out=dict(python=sys.version,numpy=np.__version__,thresholds=dict(zip(names,threshold)),summary=summary,hashes={f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ['controllers.py','plant.py','selected.json','protocol.json']})
    Path('monitor.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':run()

