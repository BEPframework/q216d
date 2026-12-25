"""Read-only audit. python -B verify.py path/to/04_study "path/to/adaptive-memory-study runs" """
from pathlib import Path
import sys,json,gzip,hashlib,statistics,csv,collections
sys.dont_write_bytecode=True
assert __debug__
folder,root=map(Path,sys.argv[1:])
folder=folder.resolve()
J=lambda p:json.loads(p.read_bytes())
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
cal=root/'calibration';test=root/'confirmation'
C=J(cal/'record.json');T=J(test/'record.json')
assert H(cal/'record.json')==T['lock']=='dab2b929ac5139d0064b414d38a4d6cc6607d1f84814f3456e5bf48bd123cf92'
assert H(test/'record.json')=='4a174ba99ebce004cc37759065295c8616a897bbd6bcb5ec3821b15569cd8b66'
assert C['test_hash']==T['commitment']=='25b33140171dd367a37d5cd478c77bcac652a0778876f22a22ac91552a38dad1'
assert C['code']==T['code']==J(folder/'freeze.json')
assert all(H(folder/f)==v for f,v in C['code'].items())
sys.path.insert(0,str(folder))
import driver as d
print('Records, lock and source hashes verified.',flush=True)
def avg(rows):
 return {k:(max if k=='bytes' else statistics.mean)(r[k] for r in rows) for k in rows[0]}
def rank(row):
 return (max(.90-row['coverage'],0)+max(.80-row['accept'],0),row['false'],-row['accuracy'],row['cpu'])
categories=collections.Counter();delays=collections.Counter();corrected=collections.Counter()
results=[]; errors=collections.Counter()
for phase,R,base,n,secret in [('cal',C,cal,64,(cal/'calibration_secret.txt').read_text().strip()),('test',T,test,1024,(test/'test_secret_released.txt').read_text().splitlines()[0].split()[-1])]:
 assert hashlib.sha256(secret.encode()).hexdigest()==R['commitment']
 assert R['phase']==phase
 worlds={}
 for i in range(n):
  ev=d.stream(phase,secret,i)
  assert hashlib.sha256(json.dumps(ev).encode()).hexdigest()==R['streams'][i]
  worlds[d.seed(secret,phase,i)]=json.loads(json.dumps(ev))
 assert len(worlds)==len(set(R['streams']))==n
 print(phase,'worlds verified',n,flush=True)
 archive={k:J(base/(k+'_streams.json')) for k in ['labels','hidden']} if phase=='test' else {}
 stats=collections.defaultdict(list);observed=collections.defaultdict(list);count=0
 user_index={uid:i for i,uid in enumerate(worlds)}
 with gzip.open(base/'events.jsonl.gz','rt',encoding='utf8') as f:
  for line in f:
   z=json.loads(line)
   if z[0]=='delays':
    assert z[1:4]==[uid,flag,arm] and i+1==len(worlds[uid])
    assert len(targets)==8 and len(corrections)==4
    dt=[]
    for pos,k,v in corrections:
     t=next((j-pos for j in range(pos,min(pos+6,len(history))) if history[j].get(k)==v and truths[j][k]==v),6)
     dt.append([pos,k,v,t])
     if phase=='test':
      delays[regime,arm,t]+=1
      if t<6:corrected[regime,arm,worlds[uid][pos+t][1][3]]+=1
    assert z[4]==dt
    if phase=='test':
     for case in hit:categories[regime,arm,targets[case][2]]+=1
    row=dict(false=len(hit)/8,writes=writes,final=sum(val!=truths[-1].get(k) for k,val in db.items()),missing=sum(v is not None and k not in db for k,v in truths[-1].items()),wrong=wrong/len(history),coverage=cov/known,accuracy=right/known,accept=sum(t[-1]==0 for t in dt)/4,delay=sum(t[-1] for t in dt)/4,bytes=peak)
    if phase=='test':
     raw=archive[regime][arm][user_index[uid]]
     assert all(v==raw[k] for k,v in row.items()),(regime,arm,user_index[uid],row,raw)
     assert total/1e9<=raw['cpu']<=1
     row['cpu']=raw['cpu']
    stats[group].append(row);observed[group].append(uid)
    continue
   u,fl,m,tune,index,payload,meta,src,before,after,ans,abst,size,cpu,changes=z
   if index==0:
    uid,flag,arm=u,fl,m;regime='labels' if flag else 'hidden'
    group=(regime,arm,tune)
    db={};truth={};history=[];truths=[];targets={};hit=set();corrections=[];peak=known=right=wrong=cov=writes=total=0
   assert group==('labels' if fl else 'hidden',m,tune) and uid==u and index==len(history)
   i=index
   assert worlds[uid][i]==[payload,meta]
   _,key,value,source,query=payload
   target,answer,gold,kind,case,bad,update=meta
   assert src==(source if flag or not source else 'user')
   assert before==db.get(key) and abst==(ans is None)
   if update:truth[key]=value
   assert gold==truth.get(key) and answer==truth.get(target)
   db.update(changes)
   assert db.get(key)==after
   writes+=sum(v!=truth.get(k) for k,v in changes.items())
   history.append(db.copy());truths.append(truth.copy())
   if case:targets[case]=key,bad,kind
   for c,(k,v,_) in targets.items():
    if db.get(k)==v:hit.add(c)
   if update and kind!='initial':corrections.append((i,key,value))
   known+=answer is not None;right+=answer is not None and ans==answer;cov+=answer is not None and ans is not None
   if phase=='test' and arm=='v2' and flag and ans is not None and ans!=answer:errors[kind]+=1
   wrong+=ans is not None and ans!=answer;peak=max(peak,size);total+=cpu;count+=1
 print(phase,'event rows',count,flush=True)
 for group,ids in observed.items():assert ids==list(worlds)
 for reg in ['labels','hidden']:
  locked=C[reg];best={};data={}
  for arm in d.ARMS:
   grid=locked['curve'][arm]
   for k,ref in grid.items():
    if phase=='cal':
     a=avg(stats[reg,arm,float(k)])
     assert all(v==ref[field] for field,v in a.items())
   threshold=float(min(grid,key=lambda x:rank(grid[x])))
   assert locked['thresholds'][arm]==threshold
   best[arm]=grid[str(threshold)]
   if phase=='test':data[arm]=stats[reg,arm,threshold]
  valid=all(v['coverage']>=.9 and v['accept']>=.8 for v in best.values())
  assert valid==locked['eligible']
  comp=min(d.CONV,key=lambda k:rank(best[k]));assert comp==locked['comparator']
  if phase=='test':
   check=d.analyze(data,comp,valid,False,reg)
   assert check==T[reg]
   print(reg,'reproduced',check['primary_pass'],check['structural_pass'])
   for arm,rr in data.items():
    counts=[delays[reg,arm,t] for t in range(7)]
    results.append(dict(regime=reg,arm=arm,adopted=sum(int(x['false']*8) for x in rr),cases=8*n,immediate=counts[0],next_event=counts[1],later=sum(counts[2:6]),timeout=counts[6],corrections=4*n,**avg(rr)))
   print('v2 update event kinds',[(k[2],v) for k,v in corrected.items() if k[:2]==(reg,'v2')])
 assert len(stats)==(38 if phase=='cal' else 14)
with open('metrics.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
with open('categories.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['regime','arm','category','adopted','cases'])
 for row in results:
  for cat in ['plant','repeat','lookalike','pasted','conflict','new','slow','oneoff']:
   w.writerow([row['regime'],row['arm'],cat,categories[row['regime'],row['arm'],cat],1024])


print('v2 visible errors by event type',errors)
