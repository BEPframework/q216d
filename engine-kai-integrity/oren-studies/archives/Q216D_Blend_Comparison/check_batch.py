from uncertainty import *
import csv
maxdiff=0.
for j,s in enumerate(m.SC):
    seed=2831+67*j
    for fault in m.faults:
        a,t,y=batch(s,[seed],fault,'exact')
        b,u,path=m.simulate_one(s,seed,fault)
        assert t[0]==u
        delta=max(np.max(abs(a[0,:,:6]-b[:,3:9])),np.max(abs(path-y[0])))
        maxdiff=max(delta,maxdiff)
        assert delta<1e-8,(s,fault,delta)
print('scalar cross-check',maxdiff)
cal=[];test=[];mis=[]
for j,s in enumerate(m.SC):
    for domain,start,count,rows,fault in [('exact',1000+100*j,10,cal,'clean'),('exact',2831+67*j,12,test,'sensor_ramp'),('offset',9731+103*j,8,mis,'clean')]:
        a,t,_=batch(s,list(range(start,start+count)),fault,domain)
        rows.extend(zip(a,t))
threshold=np.max([a.max(0) for a,t in cal],axis=0)
out={}
for k,name in enumerate(keys):
    ds=[]
    for a,t in test:
        hits=np.flatnonzero(a[:,k]>threshold[k])
        if len(hits) and hits[0]>=t:ds.append((int(hits[0])-int(t))*.02)
    out[name]=[sum(d<=1 for d in ds),float(np.median(ds)),sum(int(a[:,k].max()>threshold[k]) for a,t in mis)]
print(out)
Path('check.json').write_text(json.dumps(dict(maxdiff=float(maxdiff),results=out),indent=2))

