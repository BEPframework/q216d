"""Bounded int64 matrix verification. Run with assertions enabled."""
import numpy as np, json, time, statistics, sys, random
from pathlib import Path
def weights(n):
    j=np.arange(1,n+1,dtype=np.int64)
    d=1+(j-1)%9
    return {k:np.ascontiguousarray(np.column_stack(v)) for k,v in {
        'linear':(j**0,j),'square':(j**0,j*j),
        'local9':(d*d,(10-d)**2),'mirror':(j*j,j[::-1]**2),
        'same_space':(j*j+j[::-1]**2,j-j[::-1]),
        'fixed_random':tuple(np.random.default_rng(144+n).integers(1,32768,(2,n),dtype=np.int64))
    }.items()}
def project(a,b,c,w):
    return np.array_equal(a@(b@w),c@w)
def test(n,seed,reps=300):
    rng=np.random.default_rng(seed)
    r=np.random.default_rng(seed+1)
    order=random.Random(seed)
    w=weights(n)
    keys=list(w)+['rowcol','fresh_binary','fresh_integer']
    ones=np.ones(n,dtype=np.int64)
    def ok(k):
        if k=='rowcol':
            x=np.array_equal(a@(b@ones),c@ones)
            y=np.array_equal((ones@a)@b,ones@c)
            return x and y
        if k.startswith('fresh'):
            z=r.integers(0,2 if k=='fresh_binary' else 32768,size=(n,2),dtype=np.int64)
        else:z=w[k]
        return project(a,b,c,z)
    def matrix():return rng.integers(-8,9,(n,n),dtype=np.int64)
    rows={}
    for h in range(reps):
        if h%10==0:
            a,b=matrix(),matrix()
            real=a@b
        i,k=rng.choice(n,2,replace=False)
        j=int(rng.integers(n-9))
        p=int(rng.integers(1,n-2))
        m=n-1-j
        if j==m:m+=1
        t=int(rng.integers(n//2-1))
        # Mirrored four-column cancellation for the two squares.
        u=(t+1)**2+(n-t)**2
        v=(t+2)**2+(n-t-1)**2
        faults={'clean':[], 'cell':[(i,j,1)],'mirrored_pair':[(i,j,1),(i,m,-1)],
          'across_blocks':[(i,j,1),(i,j+9,-1)],
          'rectangle':[(i,j,1),(i,m,-1),(k,j,-1),(k,m,1)],
          'second_difference':[(i,p-1,1),(i,p,-2),(i,p+1,1)],
          'third_difference':[(i,p-1,1),(i,p,-3),(i,p+1,3),(i,p+2,-1)],
          'mirror_cancel':[(i,t,v),(i,n-1-t,v),(i,t+1,-u),(i,n-2-t,-u)],
          'dense_row':[(i,z,int(rng.choice([-1,1]))) for z in range(n)]}
        for name,changes in faults.items():
            c=real.copy()
            for rr,cc,delta in changes:c[rr,cc]+=delta
            assert np.array_equal(real,c)==(name=='clean')
            assert n*(64*n+2*n*n)*max(n*n*2,32768)<2**63
            flags={key:int(not ok(key)) for key in keys}
            assert flags['same_space']==flags['mirror']
            if name=='clean':assert not any(flags.values())
            row=rows.setdefault(name,dict.fromkeys(keys,0))
            for key in keys:row[key]+=flags[key]
    # Timings include fresh draws and equality, exclude one-time construction of fixed arrays.
    times={k:[] for k in keys+['repeat']}
    seq=list(times)
    for h in range(170):
        if h%10==0:
            a,b=matrix(),matrix()
            c=a@b
        order.shuffle(seq)
        for key in seq:
            start=time.perf_counter_ns()
            passed=np.array_equal(a@b,c) if key=='repeat' else ok(key)
            elapsed=(time.perf_counter_ns()-start)/1000
            assert passed
            if h>=10:times[key].append(elapsed)
    data={'size':n,'seed':seed,'attempts_per_row':reps,'counts':rows,
          'time_us_p25_median_p75':{k:np.percentile(v,[25,50,75]).tolist() for k,v in times.items()}}
    print(n,{k:round(v[1],1) for k,v in data['time_us_p25_median_p75'].items()},flush=True)
    return data
if __name__=='__main__':
    data={'numpy':np.__version__,'python':sys.version,'runs':[test(108,31415),test(216,27182)]}
    Path('matrix_dual.json').write_text(json.dumps(data,indent=2))

