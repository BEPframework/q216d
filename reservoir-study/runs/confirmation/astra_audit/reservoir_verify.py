from pathlib import Path as P
import numpy as np, json, hashlib,sys,csv
root=P(sys.argv[1]);c=root/'runs/confirmation';f=root/'frozen'
J=lambda p:json.loads(p.read_bytes())
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
cal=root/'runs/calibration/record.json';a=J(cal);r=J(c/'record.json');p=J(c/'narma10_full_predictions.json')
secret=(c/'test_secret_released.txt').read_text().splitlines()[0].split()[-1]
assert hashlib.sha256(secret.encode()).hexdigest()==a['test_hash']==r['commitment']
assert H(cal)==r['lock']=='f01f77a2a0dba5183bfc52d7f3d2a6a355ef6834722f1a5b0c761b6a19725215'
assert H(c/'record.json')=='af6e446e3e098d0a2b371569ac7c0f5dcac0f51d1f56a4a68ac17f3fa2a2683f'
assert a['code']==r['code']==J(f/'freeze.json') and all(H(f/k)==v for k,v in r['code'].items())
print('Hashes OK. Wrapper',H(c/'run_fixed.py'))
R={(int(i),fam,arm):v for key,v in r['runs'].items() for i,fam,arm,_ in [key.split('|',3)]}
S=r['result']['per_seed_narma10'];n=40
def scores(arm,skip='skip'):
 return np.array([next(iter(R[i,'uniform',arm]['scores']['narma10|'+skip].values())) for i in range(n)])
for k,v in S.items():
 vals={'direct_input':lambda:scores('disconnected'),'fully_disconnected':lambda:scores('disconnected','noskip'),'shuffled':lambda:np.mean([scores('shuffled'+str(j)) for j in range(3)],axis=0)}
 assert np.allclose(vals.get(k,lambda:scores(k))(),v,atol=1e-12,rtol=0)
 print(k,round(np.mean(v),7))
x=np.array(S['full']);idx=np.random.default_rng(241221).integers(0,n,(10000,n))
D=r['result']['decisions']
for k in ['fully_disconnected','direct_input','substitute','esn360','reset']:
 if k not in S:continue
 y=np.array(S[k]);v=[1-x.mean()/y.mean(),*np.quantile(1-x[idx].mean(1)/y[idx].mean(1),[.025,.975])]
 src=D['finding1_input_dependent']['contrasts'].get(k) or D['finding2_competitive']['all_conventional'][k]
 assert np.allclose(v,[src[t] for t in ('gain','lo','hi')])
 print(k,'gain CI',*[round(float(w),6) for w in v])
with open('predictions_check.csv','w',newline='') as out:
 w=csv.writer(out);w.writerow(['seed','reported_full','saved_vector_nrmse','matches','retry'])
 for i in range(n):
  for retry in range(1000):
   seed='\x1f'.join([secret+'|test|'+str(i),'uniform','narma-retry',str(retry)])
   u=np.random.default_rng(int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8],'big')).uniform(0,.5,7500)
   y=[0.]*10
   for t,ut in enumerate(u):
    y.append(.3*y[-1]+.05*y[-1]*sum(y[-10:])+1.5*ut*(u[t-9] if t>=9 else 0)+.1)
    if not 0<=y[-1]<=10:break
   else:break
  target=np.array(y[-2000:]);score=float(np.linalg.norm(p[str(i)]-target)/np.linalg.norm(target-target.mean()))
  matches=[k for (j,fam,k),v in R.items() if j==i and fam=='uniform' and (k=='full' or k.startswith('cons')) and abs(score-next(iter(v['scores']['narma10|skip'].values())))<1e-6]
  if matches!=['full']:print('Exception',i,matches,score,x[i])
  if i<3:p[str(i)]=J(P('reconstructed_'+str(i)+'.json'))
  assert abs(np.linalg.norm(p[str(i)]-target)/np.linalg.norm(target-target.mean())-x[i])<1e-6
  w.writerow([i,x[i],score,','.join(matches),retry])
print('Saved vector count',len(p))
P('narma10_full_predictions_reconstructed.json').write_text(json.dumps(p))
print('All merged scores agree within 1e-6')
