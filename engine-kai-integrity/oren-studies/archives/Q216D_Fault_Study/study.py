"""Run in this directory with Python 3.10+ and cryptography."""
from pathlib import Path
import random, math, csv, time, statistics, zlib, json, sys, secrets
sys.path.insert(0, str(Path(__file__).resolve().parent/'original'))
import q216d_crypto as q
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from itertools import combinations,product

r=random.Random(20261214)
N=1<<108
B=8000-(-3375)
assert B==5**3*7*13
def scales(x,k):
    return tuple(x%(p**(e*i)) for i in range(1,k+1) for p,e in [(5,3),(7,1),(13,1)])
def grid(x):
    rows=cols=0
    for i in range(12):
        v=(x>>(9*i))&511
        rows |= (v.bit_count()%2)<<i
        cols ^= v
    return (rows<<9)|cols
def crc(x):return zlib.crc32(x.to_bytes(14,'big'))
def mirror(x):
    return x^(N-1)
checks={'Parity':(1,lambda x:x.bit_count()%2),'Grid':(21,grid),'CRC32':(32,crc),
        'Prime27':(27,lambda x:x%134217689),'Complement':(108,mirror),'Copy':(108,lambda x:x)}
for k in (2,8,9,12):
    checks[f'Hierarchy{k}']=(sum((p**(e*i)-1).bit_length() for i in range(1,k+1) for p,e in [(5,3),(7,1),(13,1)]),lambda x,k=k:scales(x,k))
    checks[f'Residue{k}']=((B**k-1).bit_length(),lambda x,k=k:x%(B**k))
cases={}
def flips(masks):
    return [(x,x^m) for m in masks for x in [r.randrange(N)]]
cases['Clean']=[(x,x) for x in (r.randrange(N) for _ in range(1000))]
cases['One bit']=flips(1<<i for i in range(108))
cases['Two bits']=flips((1<<i)|(1<<j) for i,j in combinations(range(108),2))
cases['Grid rectangle']=flips(sum(1<<(9*i+j) for i,j in product(rows,cols)) for rows in combinations(range(12),2) for cols in combinations(range(9),2))
cases['Burst 1-32']=flips(((1<<w)-1)<<i for w in range(1,33) for i in range(109-w))
cases['Random change'] = flips(r.randrange(1,N) for _ in range(10000))
for label,m in [('CM step 2',B**2),('CM step 8',B**8),('Control step',134217689)]:
    cases[label]=[(x,x+m) for x in (r.randrange(N-m) for _ in range(1000))]
rows=[]
for label,pairs in cases.items():
    hits={name:[f(x)!=f(y) for x,y in pairs] for name,(_,f) in checks.items()}
    for k in (2,8,9,12):assert hits[f'Hierarchy{k}']==hits[f'Residue{k}']
    for name,flags in hits.items():
        rows.append([label,name,len(flags),sum(flags),len(flags)-sum(flags)])
with open('coverage.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['case','method','trials','flagged','unflagged']);w.writerows(rows)
samples=[r.randrange(N) for _ in range(1000)]
with open('cost.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['method','packed_check_bits','median_ns_per_encoding'])
    for name,(bits,fn) in checks.items():
        t=[]
        for _ in range(7):
            start=time.perf_counter_ns()
            for x in samples:fn(x)
            t.append((time.perf_counter_ns()-start)/len(samples))
        w.writerow([name,bits,round(statistics.median(t),1)])
# In the Hurwitz order, 2x-tr(x) has three integral coordinates of equal parity.
norms={n:sum(a*a+b*b+c*c==n and a%2==b%2==c%2 for a,b,c in product(range(-4,5),repeat=3)) for n in range(1,17)}
assert norms[3]==8 and norms[4]==6 and norms[8]==12
assert B**8<N<B**9
result={'fault_trials':sum(len(v) for k,v in cases.items() if k!='Clean'),'hurwitz_counts':norms,'B':B,'B8':B**8,'B9':B**9,'domain_size':N}
# Independent random keys for the two arms. Sequence number is per session.
for arm in ['snapshot','direct_aad']:
    key=secrets.token_bytes(32)
    aes=AESGCM(key)
    state=tuple(r.randrange(N) for _ in range(12))
    def seal(seq):
        ctx=b'lab-session/'+seq.to_bytes(8,'big')
        if arm=='snapshot':return q.seal(key,state,b'test',ctx)
        nonce=secrets.token_bytes(12)
        return nonce+aes.encrypt(nonce,b'test',q.encode_state(state)+ctx)
    def accept(seq,packet,s):
        ctx=b'lab-session/'+seq.to_bytes(8,'big')
        try:
            if arm=='snapshot':return q.open_sealed(key,s,packet,ctx)==b'test'
            return aes.decrypt(packet[:12],packet[12:],q.encode_state(s)+ctx)==b'test'
        except InvalidTag:return False
    counts=dict(fresh=0,replay=0,guarded_replay=0,guarded_fresh=0,wrong_state=0,restored_old_counter=0,modified=0)
    high=-1
    for i in range(1000):
        packet=seal(i)
        counts['fresh']+=accept(i,packet,state)
        counts['replay']+=accept(i,packet,state)
        changed=list(state);changed[i%12]^=1<<(i%108)
        counts['wrong_state']+=accept(i,packet,changed)
        counts['modified']+=accept(i,packet[:-1]+bytes([packet[-1]^1]),state)
        def guarded(seq,high):
            if seq!=high+1 or not accept(seq,packet,state):return high,0
            return seq,1
        old=high
        high,ok=guarded(i,high);counts['guarded_fresh']+=ok
        high,ok=guarded(i,high);counts['guarded_replay']+=ok
        counts['restored_old_counter']+=guarded(i,old)[1]
    result[arm]=counts
print(result)
Path('summary.json').write_text(json.dumps(result,indent=2))
