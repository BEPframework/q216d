from uncertainty import *
import csv
def get(prefix):
    b=np.load(prefix+'.npz')
    assert list(b['keys'])==keys
    return b['peaks'].transpose(1,2,0,3,4).reshape(-1,3,800,10)
def cutoff(clean,n):
    return np.partition(clean,799-n,axis=0)[799-n]
def events(test,th):
    pre=test[:,0]>th
    return (test[:,1]>th)&~pre
rows=[];ci=[]
rng=np.random.default_rng(419)
for domain in ['tau','mixed']:
    cal=get(domain+'_cal')[0,2]
    test=get(domain+'_test')
    for mode in ['frozen','matched']:
        for n in [8,40,80]:
            ref=cal if mode=='frozen' else test[0,2]
            th=cutoff(ref,n)
            assert np.all((ref>th).sum(0)==n)
            hit=events(test,th)
            for k,name in enumerate(keys):
                row=dict(domain=domain,mode=mode,target=n/800,method=name,threshold=th[k],clean=int((test[0,2,:,k]>th[k]).sum()))
                for j,f in enumerate(m.faults[1:],1):
                    row[f]=int(hit[j,:,k].sum())
                    row[f+'_early']=int((test[j,0,:,k]>th[k]).sum())
                    row[f+'_eventual']=int(((test[j,2,:,k]>th[k])&(test[j,0,:,k]<=th[k])).sum())
                rows.append(row)
                if n==40:print(domain,mode,name,row['clean'],*[row[f] for f in m.faults[1:]])
            if n!=40:continue
            def sample():return (100*np.arange(8)[:,None]+rng.integers(100,size=(8,100))).ravel()
            def rate(a):
                return np.concatenate([a[1:4].mean(1),a[1:4].mean((0,1))[None,:]])
            obs=rate(hit)
            estimates=[]
            for rep in range(1500):
                idx=sample()
                cut=cutoff(ref[sample() if mode=='frozen' else idx],40)
                estimates.append(rate(events(test[:,:,idx,:],cut)))
            estimates=np.array(estimates)
            for k in [0,1,4,5,6,7,8,9]:
                for i,label in enumerate(m.faults[1:4]+['average']):
                    lo,hi=np.percentile(100*(estimates[:,i,3]-estimates[:,i,k]),[2.5,97.5])
                    ci.append(dict(domain=domain,mode=mode,versus=keys[k],fault=label,mirror_minus_other_pp=100*(obs[i,3]-obs[i,k]),lo=lo,hi=hi))
for path,x in [('comparison.csv',rows),('paired_intervals.csv',ci)]:
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=x[0].keys());w.writeheader();w.writerows(x)

