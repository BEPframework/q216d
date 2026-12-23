"""Complex128 FFT verification study. No external datasets."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import numpy as np,random,sys,json,time
from pathlib import Path
def reverse(n):
    j=np.arange(n)
    r=np.zeros_like(j)
    for i in range(n.bit_length()-1):r=2*r+((j>>i)&1)
    return r
class Trial:
    def __init__(self,n,seed):
        self.n=n
        self.rng=np.random.default_rng(seed)
        self.rev=reverse(n)
        self.tw=[np.exp(-1j*np.pi*np.arange(m)/m) for m in [2**i for i in range(n.bit_length()-1)]]
        self.rot=np.exp(-2j*np.pi*np.arange(n)/n)
        self.w=np.random.default_rng(834+n).standard_normal(n)+1j*np.random.default_rng(206+n).standard_normal(n)
        self.v=np.fft.fft(self.w)
        self.k=0
        self.phase=np.exp(-2j*np.pi*np.arange(16)[:,None]*np.arange(16)/16)
        self.twist=np.exp(-2j*np.pi*np.arange(16)[:,None]*np.arange(n//16)/n)
        self.shortrev=reverse(n//16)
    def signal(self):
        return self.rng.standard_normal(self.n)+1j*self.rng.standard_normal(self.n)
    def dit(self,x,injection=None):
        a=x[self.rev]
        for level,w in enumerate(self.tw):
            m=len(w)
            b=a.reshape(-1,2*m)
            u=b[:,:m].copy()
            v=b[:,m:]*w
            b[:,:m]=u+v
            b[:,m:]=u-v
            if injection is not None and injection[0]==level:a[injection[1]]+=.01
        return a
    def dif(self,x,manual):
        # First four frequency splits fused into one residue-class projection.
        r=self.k%16
        a=(self.phase[r]@x.reshape(16,-1))*self.twist[r]
        if not manual:return np.fft.fft(a)
        m=a.size
        while m>1:
            h=m//2
            b=a.reshape(-1,m)
            lo=b[:,:h];hi=b[:,h:]
            diff=lo-hi
            lo+=hi
            hi[:]=diff*self.dif_tw[h]
            m=h
        return a[self.shortrev]
    def prepare(self):
        self.dif_tw={h:np.cos(np.pi*np.arange(h)/h)-1j*np.sin(np.pi*np.arange(h)/h) for h in (2**k for k in range(self.n.bit_length()-5))}
    def methods(self):
        n=self.n
        def energy(x,y):
            v=np.vdot(x,x).real
            return abs(np.vdot(y,y).real/n-v)<=1e-10*v+1e-12
        def plain(x,y):return abs(y.sum()-n*x[0])<=1e-9*n
        def weighted(x,y):return abs(self.w@y-self.v@x)<=1e-9*n
        def both(x,y):return plain(x,y) and energy(x,y)
        def rich(x,y):return weighted(x,y) and energy(x,y)
        def partial(x,y):return np.max(abs(self.dif(x,False)-y[self.k%16::16]))<=1e-8
        def manual(x,y):return np.max(abs(self.dif(x,True)-y[self.k%16::16]))<=1e-8
        def repeat(x,y):return np.max(abs(np.fft.fft(x)-y))<=1e-8
        def hybrid(x,y):return partial(x,y) and both(x,y)
        return dict(sum_energy=both,weighted=weighted,weighted_energy=rich,paired=partial,manual=manual,hybrid=hybrid,repeat=repeat)
def run(n,seed,count):
    T=Trial(n,seed);T.prepare()
    methods=T.methods()
    rng=T.rng
    report={};err=0
    for i in range(count):
        x=T.signal();T.k=i
        y=T.dit(x)
        err=max(err,float(np.max(abs(y-np.fft.fft(x)))))
        j,k=rng.choice(n,2,replace=False)
        cases={'clean':y,'internal':T.dit(x,(int(rng.integers(len(T.tw)-1)),j)),
              'time_shift':T.rot*y}
        for label in ['single','opposite','swap','phase','burst','triple']:
            b=y.copy()
            if label=='single':b[j]+=.01
            if label=='opposite':b[j]+=.01;b[k]-=.01
            if label=='swap':b[j],b[k]=b[k],b[j]
            if label=='phase':b[j]*=np.exp(.001j)
            if label=='burst':b[(j+np.arange(8))%n]+=.01
            if label=='triple':b[(j+np.arange(3))%n]+=.01*np.array([1,-2,1])
            cases[label]=b
        wrong=x.copy();wrong[j]+=.01
        cases['shared_input']=T.dit(wrong)
        for name,b in cases.items():
            source=wrong if name=='shared_input' else x
            if name!='clean':assert np.max(abs(b-y))>1e-8
            flags={key:int(not f(source,b)) for key,f in methods.items()}
            assert flags['manual']==flags['paired']
            row=report.setdefault(name,dict.fromkeys(flags,0))
            for key,z in flags.items():row[key]+=z
    assert not any(report['clean'].values())
    times={key:[] for key in [*methods,'numpy_fft','dit_fft']}
    order=random.Random(seed)
    seq=list(times)
    for i in range(180):
        x=T.signal();y=T.dit(x);T.k=i
        order.shuffle(seq)
        for key in seq:
            t=time.perf_counter_ns()
            if key=='numpy_fft':out=np.fft.fft(x)
            elif key=='dit_fft':out=T.dit(x)
            else:ok=methods[key](x,y)
            elapsed=(time.perf_counter_ns()-t)/1000
            if key in methods:assert ok
            if i>=20:times[key].append(elapsed)
    out=dict(n=n,seed=seed,per_case=count,counts=report,max_clean_error=err,us={k:np.percentile(v,[25,50,75]).tolist() for k,v in times.items()})
    print(n,report,{k:round(v[1],2) for k,v in out['us'].items()},flush=True)
    return out
if __name__=='__main__':
    result=dict(python=sys.version,numpy=np.__version__,runs=[run(4096,2213,320),run(65536,3351,320)])
    Path('fft_study.json').write_text(json.dumps(result,indent=2))

