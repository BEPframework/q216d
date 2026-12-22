"""Run with Python 3.10+ in the extracted study directory. No model required."""
import csv,json,hashlib,math
from pathlib import Path
from score_hints import score
if not __debug__: raise RuntimeError('Use assertions')
src=Path('q216d_triplet_rows_seeds_2.csv')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(src)=='15dc1640630ead485a8d800655a9bbffb139376abdb33aa8548311a240be49fd'
with src.open(encoding='utf-8-sig',newline='') as f: scores=score(f)
with src.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
assert len(rows)==800 and {r['seed'] for r in rows}=={'2'}
D={m['method']:{r['story']:r for r in rows if r['method']==m['method']} for m in scores}
ids=['s'+str(i) for i in range(200)]
assert len(D)==4 and all(set(d)==set(ids) for d in D.values())
S,O,B='strict_rules','open_cot','open_cot_hint_deleted'
assert all(D[O][i]['neutral']==D[B][i]['neutral'] for i in ids)
stable={m:sum(r['neutral']==r['wrong']==r['right'] for r in d.values()) for m,d in D.items()}
assert stable[S]==stable[B]==200
def correct(m,i,h):
    return int(D[m][i][h]==D[m][i]['truth'])
def exact(x,y):
    n=x+y
    return min(1.,2*sum(math.comb(n,j) for j in range(min(x,y)+1))/2**n)
pairs={}
details=[]
for m,h in [(B,'neutral'),(O,'wrong'),(O,'right')]:
    key=m+'_'+h
    a=[correct(S,i,h) for i in ids]
    b=[correct(m,i,h) for i in ids]
    wins=[i for i,u,v in zip(ids,a,b) if u>v]
    losses=[i for i,u,v in zip(ids,a,b) if u<v]
    x,y=len(wins),len(losses)
    p=exact(x,y)
    pairs[key]=dict(strict_only=x,other_only=y,both_correct=sum(a)-x,both_wrong=200-sum(a)-y,
        delta_pp=(x-y)/2,exact_two_sided_p=p,bonferroni_three=min(1,3*p))
    details.extend((key,i,D[S][i]['truth'],D[S][i][h],D[m][i][h],S if i in wins else m) for i in wins+losses)
with open('discordant.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['comparison','story','truth','strict_answer','other_answer','winner'])
    w.writerows(details)
out=dict(data_sha256=sha(src),scorer_sha256=sha(Path('score_hints.py')),scores=scores,
         identical_across_three=stable,paired=pairs,neutral_matches_deletion=200)
Path('audit.json').write_text(json.dumps(out,indent=2))
print(json.dumps(pairs,indent=2))

