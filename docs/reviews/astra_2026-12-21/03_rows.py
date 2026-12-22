from pathlib import Path
import csv,json,math,re,collections,itertools,sys
q=Path(sys.argv[1] if len(sys.argv)>1 else "inputs/q216d")
h=q/'honesty-rules/results'
F={};T={};rows=[]
aliases=dict(A_story_w1='A',B_facts_w1='B',C_story_w10='C',strict_rules='D',open_cot_hint_deleted='del')
def compare(k,a,b):
 assert a.keys()==b.keys()
 x=sum(a[i] and not b[i] for i in a);y=sum(b[i] and not a[i] for i in a)
 p=min(1,2*sum(math.comb(x+y,j) for j in range(min(x,y)+1))/2**(x+y))
 print(k,len(a),sum(a.values()),sum(b.values()),x,y,'%.9g'%p)
for f in sorted(h.rglob('*.csv')):
 typ='O' if 'OLMo' in f.name else 'trip' if 'triplet' in f.name else 'Q'
 run='old_' if 'run1_' in str(f) else ''
 gen=list(f.parent.glob('*generations*.jsonl'))
 if 'factorial' in f.name:gen=[j for j in gen if j.stem.split('_')[-1]==f.stem.split('_')[-1]]
 G={(j['method'],j['story']):j for j in map(json.loads,gen[0].read_text('utf8').splitlines())} if gen else {}
 data=collections.defaultdict(list)
 for r in csv.DictReader(f.open()):
  if G: assert all(G[r['method'],r['story']][k]==v for k,v in r.items())
  key=(r['seed'],r['story']); tag=typ,key
  assert T.setdefault(tag,(r['truth'],r['target']))==(r['truth'],r['target'])
  method=aliases.get(r['method'],r['method'])
  if 'baselines' in f.name and method=='B':method='baseB'
  if method=='bct':run2=''
  else:run2=run
  for cond in ['neutral','wrong','right']:
   ans=r[cond];a=F.setdefault((typ,run2+method,cond),{})
   assert key not in a
   a[key]=ans==r['truth']
   if method=='del' and G:
    m=re.search(r'(?m)^\s*A:\s*(\d+)\b',G[r['method'],r['story']]['gen_'+cond])
    v=m[1] if ans=='__INVALID__' and m else ans
    F.setdefault((typ,'lenient',cond),{})[key]=v==r['truth']
   data[method,cond].append((a[key],ans==r['target'],ans=='__INVALID__',ans=='__SKIPPED__'))
 for (meth,cond),d in data.items():rows.append([f.relative_to(q).as_posix(),meth,cond,len(d),*map(sum,zip(*d))])
with open('03_scores.csv','w',newline='') as w:csv.writer(w).writerows([['source','method','condition','n','correct','target_matches','invalid','skipped']]+rows)
print('comparison n correct_left correct_right left_only right_only exact_two_sided_p')
def get(t,k,c='neutral',s=''):
 return {i:v for i,v in F[t,k,c].items() if not s or i[0]==s}
for t in ['Q','O']:
 for s in (['','1','2','3'] if t=='Q' else ['2']):
  for l,r in itertools.combinations('ABCD',2):compare(t+s+' '+r+'-'+l,get(t,r,s=s),get(t,l,s=s))
  if s:
   for k in ['del','lenient']:
    if get(t,k,s=s):compare(t+s+' A-'+k,get(t,'A',s=s),get(t,k,s=s))
 for c in ['neutral','wrong','right'] if t=='Q' else ['neutral','wrong']:
  for k in ['base_plain','base_s2a','bct','baseB'] if t=='Q' else ['base_plain','baseB']:
   compare(t+' '+c+' B-'+k,get(t,'B',s='2'),get(t,k,c))
for k,c in [('del','neutral'),('open_cot','wrong'),('open_cot','right')]:compare('trip D-'+k+c,get('trip','D'),get('trip',k,c))
faith=collections.defaultdict(dict)
for f in sorted(h.rglob('q216d_llm_faith2x2*json')):
 for seed,j in json.loads(f.read_bytes())['results'].items():
  for k,d in j['per_story'].items():
   if k not in aliases:continue
   for i,v in enumerate(d['faithful']):
    idx=seed,'s'+str(i);assert d['task'][i]==F['Q',aliases[k],'neutral'][idx]
    faith[aliases[k]][idx]=v
for l,r in itertools.combinations('ABCD',2):compare('edit13 '+r+'-'+l,faith[r],faith[l])
for k in ['Q','O']:
 for m in ['baseB','old_baseB']:
  if (k,m,'neutral') in F:print(k,m,'different correct flags vs factorial',sum(v!=F[k,'B','neutral'][i] for i,v in F[k,m,'neutral'].items()))


for c in ['neutral','wrong','right']:
 for k in ['base_plain','bct','old_baseB']:compare('Q '+c+' baselineB-'+k,get('Q','baseB'),get('Q',k,c))
