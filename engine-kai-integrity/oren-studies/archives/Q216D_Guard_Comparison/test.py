import q216d_fixed as Q
import random,csv,collections,hashlib,time
from pathlib import Path
R=random.Random(141226)
polys={8:0x07,16:0x1021,32:0x04C11DB7}
primes={8:251,16:65521,32:4294967291}
def crc(x,b):
    g=(1<<b)|polys[b]
    x<<=b
    while x.bit_length()>b:x^=g<<(x.bit_length()-1-b)
    return x
def view(t):
    return [d.trit() for row in t.densities for d in row.dims]
def pack(v,n):
    if n==116:
        return sum(z<<j for j,z in enumerate(z for i,z in enumerate(v) if i%9!=4)) | (sum(v[9*i+4]*3**i for i in range(12))<<96)
    return sum((z==1)<<i for i,z in enumerate(v)) + (sum((v[9*i+4]==2)<<(108+i) for i in range(12)) if n==120 else 0)
def predict(t):
    prev=view(t)
    mask=obs=0
    # Upper bound on one-step drain and adverse noise, zero external boost.
    drop=Q.DRAIN_CAP+Q.mul(Q.mul(Q.HALF,t.sigma),Q.NOISE_K)+4
    for i,row in enumerate(t.densities):
        sums=[0,0]
        for j,d in enumerate(row.dims):
            if j==4:continue
            sums[d.trit()]+=(d.stab-Q.THETA)>>3
            if d.stab>=Q.THETA+drop:mask|=1<<(9*i+j)
        a,b=sums
        k=9*i+4
        if a>row.theta5 and b<row.theta5:prev[k]=0
        elif b>row.theta5 and a<row.theta5:prev[k]=1
        elif max(a,b)<row.low:prev[k]=2
        obs|=1<<k
    return prev,mask,obs
counts=collections.defaultdict(lambda:[0]*10)
def test(n,b,label,x,y,ref,expected,mask,obs,common=False):
    row=counts[n,b,label]
    row[0]+=1
    row[1]+=x!=y
    if x==y and label!='clean':return
    src=y if common else x
    c=crc(y,b)
    a=c!=crc(src,b)
    m=(y-src)%primes[b]!=0
    d=bool((y^expected)&obs)
    f=bool((y^expected)&mask)
    for j,h in enumerate([a,m,d,f,a or d or f,c!=crc(ref,b),(y-ref)%primes[b]!=0,y!=ref],2):row[j]+=h
lost=collections.Counter()
start=time.perf_counter()
for seed in range(8):
    t=Q.Thruster(seed+1900)
    shadow=Q.Thruster(seed+1900)
    alt=Q.Thruster(seed+9900)
    faulty=Q.Thruster(seed+1900)
    faulty.sigma=0
    for row in faulty.densities:
        for dim in row.dims:dim.sigma=0
    for s in range(150):
        before=view(t)
        pred,mask,obs=predict(t)
        alternate,altmask,_=predict(alt)
        t.update();shadow.update();alt.update();faulty.update()
        v=view(t)
        assert view(shadow)==v
        j=R.choice([i for i in range(108) if i%9!=4])
        k=9*R.randrange(12)+4
        toggle=v.copy();toggle[j]^=1
        wrong=v.copy();wrong[k]=(wrong[k]+1)%3
        changes={'wrong pole':toggle,'observer cycle':wrong,'stale output':before,'wrong seed':view(alt),'shared wrong seed':view(alt),'noise disabled':view(faulty)}
        for label,u in changes.items():
            if v!=u and pack(u,108)==pack(v,108):lost[label]+=1
        for n in [108,116,120]:
            x=pack(v,n);expected=pack(pred,n)
            o=obs if n==108 else obs|(((1<<12)-1)<<108)
            live_mask=mask
            if n==116:
                o=((1<<20)-1)<<96
                live_mask=sum(((mask>>i)&1)<<j for j,i in enumerate(i for i in range(108) if i%9!=4))
                assert [((x>>96)//3**i)%3 for i in range(12)]==v[4::9]
            assert ((x^expected)&(live_mask|o))==0
            width=R.randrange(1,33)
            faults={'clean':x,'random bit':x^(1<<R.randrange(n)),'burst':x^(((1<<width)-1)<<R.randrange(n-width+1))}
            for b in polys:
                faults['CRC collision']=x^(((1<<b)|polys[b])<<R.randrange(n-b))
                p=primes[b]
                faults['residue collision']=x+p if x+p<1<<n else x-p
                for label,y in faults.items():test(n,b,label,x,y,x,expected,live_mask,o)
                for label,u in changes.items():
                    y=pack(u,n)
                    shared=label=='shared wrong seed'
                    alt_live=altmask
                    if n==116 and shared:
                        alt_live=sum(((altmask>>i)&1)<<j for j,i in enumerate(i for i in range(108) if i%9!=4))
                    test(n,b,label,x,y,pack(view(alt if shared else shadow),n),pack(alternate,n) if shared else expected,alt_live if shared else live_mask,o,True)
with open('results.csv','w',newline='') as fp:
    w=csv.writer(fp)
    w.writerow(['bits','check','scenario','attempts','changed','crc','prime','observer','stable_rule','crc_plus_rules','shadow_crc','shadow_prime','shadow_exact'])
    for key,row in sorted(counts.items()):
        if key[2]=='clean':assert not any(row[1:])
        w.writerow([*key,*row])
print('Hidden changes',lost,'elapsed',time.perf_counter()-start)
print('engine SHA256',hashlib.sha256(Path('q216d_fixed.py').read_bytes()).hexdigest())
for key,row in sorted(counts.items()):
    if key[0]==108 or key[1]==32:print(key,row)
