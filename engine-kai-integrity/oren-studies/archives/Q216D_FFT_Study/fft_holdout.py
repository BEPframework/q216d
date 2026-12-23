"""Fresh seed, controlled blind-direction tests and persistent faults."""
from fft_study import Trial,np,json,Path
def run(n,seed):
    t=Trial(n,seed);t.prepare()
    m=t.methods()
    w2=t.rng.standard_normal(n)+1j*t.rng.standard_normal(n)
    v2=np.fft.fft(w2)
    m['second_weight']=lambda x,y:abs(w2@y-v2@x)<=1e-9*n
    rows={}
    for i in range(160):
        x=t.signal(); y=t.dit(x); t.k=i
        def evaluate(case,b):
            if case!='clean':assert np.max(abs(y-b))>1e-8
            row=rows.setdefault(case,dict.fromkeys(m,0))
            for key,fn in m.items():row[key]+=int(not fn(x,b))
        evaluate('clean',y)
        j=t.rng.choice(n,3,replace=False)
        b=y.copy();b[j[0]]+=.01
        evaluate('single',b)
        b=y.copy();b[j[:2]]=b[j[:2]][::-1]
        evaluate('swap',b)
        # Orthogonal reflection inside a complex null space preserves total energy.
        for case,indices in [('three_bin',j),('dense',slice(None))]:
            a=t.w[indices]
            direction=np.roll(a,1)-np.roll(a,-1)
            direction/=np.linalg.norm(direction)
            b=y.copy()
            b[indices]-=2*direction*np.vdot(direction,b[indices])
            evaluate(case,b)
        # Model repeated single-bin error at a fixed position over 16 consecutive frames.
        b=y.copy();b[13]+=.01
        evaluate('persistent_bin_13',b)
    assert not any(rows['clean'].values())
    print(n,rows,flush=True)
    return dict(n=n,seed=seed,per_case=160,counts=rows)
if __name__=='__main__':
    Path('fft_holdout.json').write_text(json.dumps([run(4096,781),run(65536,782)],indent=2))

