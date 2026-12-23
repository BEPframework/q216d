"""Batched equivalent of the connected controller. Python + NumPy only."""
import monitor as m
import numpy as np,math,random,sys,json
from pathlib import Path
keys=['raw','ema','cusum','mirror','shuffled','fixed','fast','mid','slow','bank_only']
perm=np.array([0,5,2,8,4,6,1,3,7])
class Bank:
    def __init__(self,n):
        self.alpha=m.Paired(**m.P).alpha
        self.risk=np.full((n,12,9),.015**2)
        self.val=None
        self.sel=[np.broadcast_to(np.arange(9),(n,12,9)).copy() for i in range(2)]
    def update(self,y):
        x=y[:,None,None]
        if self.val is None:self.val=np.broadcast_to(x,self.risk.shape).copy()
        else:
            self.risk+=(1-math.exp(-.02/.25))*((self.val-x)**2-self.risk)
            self.val+=self.alpha*(x-self.val)
    def read(self,shuffle=0):
        s=self.sel[shuffle]
        a,b=(perm[s],perm[8-s]) if shuffle else (s,8-s)
        change=np.take_along_axis(self.risk,b,2)<.98*np.take_along_axis(self.risk,a,2)
        s=np.where(change,8-s,s)
        self.sel[shuffle]=s
        return np.take_along_axis(self.val,perm[s] if shuffle else s,2).mean(axis=(1,2))
def step(w,p,u,d,tau,lag):
    a=np.exp(-.01/tau);b=np.exp(-.01/lag)
    return a*w+tau*(1-a)*(u+d)+(p-u)*(b-a)/(1/tau-1/lag),u+(p-u)*b
def batch(s,seeds,fault,domain):
    n=len(seeds);cfg=m.config(s,seeds[0])
    rng=[random.Random(int(v)) for v in seeds]
    noise=np.array([[r.gauss(0,1) for i in range(300)] for r in rng])*cfg['noise']
    params=np.array([np.random.default_rng(850000+int(v)).uniform(-1,1,4) for v in seeds])
    tau_scale=np.ones(n)
    if domain=='offset':tau_scale+=.05
    if domain in ('tau','mixed'):tau_scale+=.05*params[:,0]
    lag_scale=1.;delay_shift=np.zeros(n,dtype=int);sd=cfg['noise']
    if domain=='mixed':
        lag_scale=1+.15*params[:,1];delay_shift=np.rint(2*params[:,2]).astype(int)
        sd=sd*(1+.2*params[:,3])
    start=75+np.array(seeds)%40
    ctrl=Bank(n);bank=Bank(n);one=np.ones(n)
    w=one;p=2*one;last=p;integral=0.;cap=cfg['cap'];prev=w
    pred=one;power=p;var=0.;em=up=down=0.
    hist=np.full((n,620),2.);delay=round(cfg['delay']/.01)
    scores=[];path=[]
    for i in range(300):
        r=1. if i<50 else 1.2 if i<150 else .9
        tau=cfg['tau'] if i<100 else cfg.get('tau_after',cfg['tau'])
        d=-cfg.get('loss',0.) if 100<=i<150 else 0.
        level=np.clip((i-start+1)/100,0.,1.)
        y=w+noise[:,i]
        if fault=='sensor_ramp':y+=.12*level
        if fault=='sensor_stuck':y=np.where(i>=start,prev,y)
        ctrl.update(y)
        error=r-(.75*y+.25*ctrl.read())
        raw=2*r+5*error+integral
        if fault=='command_drift':raw+=.5*level
        cmd=np.clip(np.clip(np.clip(raw,0,cap),last-.16,last+.16),0,cap)
        allow=(abs(raw-cmd)<1e-12)|((raw>cmd)&(error<0))|((raw<cmd)&(error>0))
        integral=integral+np.where(allow,.5*error*.02,0.)
        z=(y-pred)/np.sqrt(var+sd**2)
        pred=pred+var/(var+sd**2)*(y-pred);var=var*(sd**2/(var+sd**2))
        bank.update(z);b=bank.read();sh=bank.read(1)
        em=.9*em+.1*z;up=np.maximum(0.,up+z-.5);down=np.maximum(0.,down-z-.5)
        if not i:f=np.tile(z,(3,1))
        else:f+=np.array([.5,.1,.02])[:,None]*(z-f)
        scores.append(np.abs(np.stack([z,em,np.maximum(up,down),.75*z+.25*b,.75*z+.25*sh,
            .75*z+.25*bank.val.mean(axis=(1,2)),*(.75*z+.25*f),b],axis=1)))
        path.append(np.stack((w,y,cmd),axis=1));last=cmd;prev=y
        for h in (0,1):
            j=20+2*i+h;hist[:,j]=cmd
            u=hist[:,j-delay];known=hist[np.arange(n),j-delay-delay_shift]
            pred,power=step(pred,power,known,d,tau*tau_scale,cfg['lag']*lag_scale)
            var=var*np.exp(-.02/(tau*tau_scale))+.000001
            if fault=='power_fade':u=u*(1-.22*level)
            w,p=step(w,p,u,d,tau,cfg['lag'])
    scores=np.stack(scores,axis=1);path=np.stack(path,axis=1)
    assert np.isfinite(scores).all()
    return scores,start,path
def collect(domain,base,count,faults,label):
    data=[]
    for j,s in enumerate(m.SC):
        seeds=list(range(base+j*1000,base+j*1000+count))
        for fault in faults:
            a,start,path=batch(s,seeds,fault,domain)
            if fault=='clean':ref=path
            assert all(np.array_equal(x[:t],y[:t]) for x,y,t in zip(ref,path,start))
            before=np.stack([x[:t].max(0) for x,t in zip(a,start)])
            deadline=np.stack([x[t:t+51].max(0) for x,t in zip(a,start)])
            data.append((before,deadline,a.max(axis=1)))
        print(label,s,flush=True)
    np.savez(label+'.npz',peaks=np.array(data).reshape(8,len(faults),3,count,len(keys)),keys=keys,faults=faults,base=base)
if __name__=='__main__':
    assert m.P==dict(kp=5.,ki=.5,scale=.25,blend=.25)
    for domain,offset in [('tau',0),('mixed',100000)]:
        collect(domain,20000+offset,100,['clean'],domain+'_cal')
        collect(domain,40000+offset,100,m.faults,domain+'_test')

