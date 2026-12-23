"""Exact integer sum/difference product. Each 9-column block leaves its observer untouched."""
from matrix_dual import *
def run(n):
    rng=np.random.default_rng(4500+n)
    def mat():return rng.integers(-8,9,(n,n),dtype=np.int64)
    L=np.array([j for j in range(n) if j%9<4])
    R=L+8-2*(L%9)
    def encode(b):
        z=b.copy()
        l,r=b[:,L],b[:,R]
        z[:,L]=l+r
        z[:,R]=l-r
        return z
    def decode(z):
        y=z.copy()
        s,d=z[:,L],z[:,R]
        y[:,L]=(s+d)>>1
        y[:,R]=(s-d)>>1
        return y
    def consistent(y,z):return np.array_equal(encode(y),z)
    w=weights(n)['fixed_random']
    times={k:[] for k in ['direct','direct_checked','paired_checked','paired_both']}
    order=random.Random(n)
    rows={}
    for h in range(110):
        if h%5==0:a,b=mat(),mat()
        ref=a@b
        keys=list(times)
        order.shuffle(keys)
        for key in keys:
            start=time.perf_counter_ns()
            if key.startswith('direct'):
                y=a@b
                ok=key=='direct' or project(a,b,y,w)
            else:
                z=a@encode(b)
                y=decode(z)
                ok=consistent(y,z) and (key=='paired_checked' or project(a,b,y,w))
            elapsed=(time.perf_counter_ns()-start)/1000
            assert ok and np.array_equal(y,ref)
            if h>=10:times[key].append(elapsed)
        if h<10:continue
        i=rng.integers(n);j=rng.choice(L)
        for kind in ['sum_plus_one','sum_plus_two','center_plus_one','decoded_plus_one','input_plus_one']:
            bad=z.copy()
            if kind=='input_plus_one':
                bb=b.copy()
                bb[i,j]+=1
                bad=a@encode(bb)
            if kind.startswith('sum'):bad[i,j]+=1 if kind.endswith('one') else 2
            if kind=='center_plus_one':bad[i,j-j%9+4]+=1
            yy=decode(bad)
            if kind=='decoded_plus_one':yy[i,j]+=1
            row=rows.setdefault(kind,dict(attempts=0,changed=0,internal=0,projection=0))
            row['attempts']+=1
            row['changed']+=int(not np.array_equal(yy,ref))
            row['internal']+=int(not consistent(yy,bad))
            row['projection']+=int(not project(a,b,yy,w))
    return dict(n=n,counts=rows,median_us={k:statistics.median(t) for k,t in times.items()})
if __name__=='__main__':
    d=[run(n) for n in (108,216)]
    print(d)
    Path('paired_product.json').write_text(json.dumps(d,indent=2))

