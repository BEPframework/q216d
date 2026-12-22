"""Run with Python 3.10+ and the uploads_from_nico directory as argument."""
import sys,csv,json,math,re,hashlib
from pathlib import Path
if not __debug__:raise RuntimeError("Enable assertions")
base=Path(sys.argv[1])
control='open_cot_hint_deleted'
A='A_story_w1'
cells=[A,'B_facts_w1','C_story_w10','strict_rules']
def find(pattern):
    files=list(base.glob(pattern))
    if not files:return None
    assert len({hashlib.sha256(f.read_bytes()).hexdigest() for f in files})==1
    return files[0]
def match(pattern,s):
    m=re.search(pattern,s)
    return str(int(m[1])) if m else None
def paired(a,b):
    w=sum(x and not y for x,y in zip(a,b))
    l=sum(y and not x for x,y in zip(a,b))
    p=min(1,2*sum(math.comb(w+l,i) for i in range(min(w,l)+1))/2**(w+l))
    return dict(A_only=w,control_only=l,p=p)
result={}
details=[]
for seed in [1,2,3]:
    f=find(f'*factorial_rows_seeds_{seed}.csv')
    rows=list(csv.DictReader(f.open(encoding='utf-8-sig')))
    assert all(x['seed']==str(seed) for x in rows)
    idx={(x['method'],x['story']):x for x in rows}
    assert len(idx)==len(rows)
    ids=['s'+str(i) for i in range(200)]
    a=[idx[A,i]['neutral']==idx[A,i]['truth'] for i in ids]
    c=[idx[control,i] for i in ids]
    assert all(idx[m,i]['truth']==idx[control,i]['truth'] and idx[m,i]['neutral']!='__INVALID__' for m in cells for i in ids)
    out=result[seed]=dict(A=sum(a),original=sum(x['truth']==x['neutral'] for x in c),invalid=sum(x['neutral']=='__INVALID__' for x in c))
    g=find(f'*factorial_generations_seeds_{seed}.jsonl')
    if seed==2 and g is None:g=find('*factorial_generations.jsonl')
    if not g:continue
    records=[json.loads(l) for l in g.open(encoding='utf8')]
    raw={x['story']:x for x in records if x['method']==control and x['seed']==str(seed)}
    assert len(raw)==200
    first=[];fallback=[];conflicts=[]
    for x in c:
        y=raw[x['story']]
        assert all(x[k]==y[k] for k in x)
        s=y['gen_neutral']
        strict=match(r'Answer:\s*(-?\d+)',s)
        lead=match(r'^\s*A:\s*(-?\d+)',s)
        plain=match(r'(?i)\bthe answer is\s*(-?\d+)',s)
        assert (strict or '__INVALID__')==x['neutral']
        recovered=strict or lead or plain
        assert recovered is not None
        if len({z for z in [strict,lead,plain] if z is not None})>1:conflicts.append(x['story'])
        first.append((lead or strict or plain)==x['truth'])
        fallback.append(recovered==x['truth'])
        details.append([seed,x['story'],x['truth'],strict,lead,plain,recovered,idx[A,x['story']]['neutral']])
    out.update(fallback=sum(fallback),first=sum(first),conflicts=conflicts,paired=paired(a,fallback),first_paired=paired(a,first))
with open('labels.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['seed','story','truth','Answer_label','leading_A','answer_is','fallback','cell_A']);w.writerows(details)
print(json.dumps(result,indent=2))
Path('results.json').write_text(json.dumps(result,indent=2))

