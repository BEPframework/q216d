from monitor import *
def run_holdout():
    thresholds=json.loads(Path('monitor.json').read_text())['thresholds']
    groups={'EMA_plus_duplicate':['ema','duplicate'],'combined':['ema','duplicate','assertion'],'mirror_only':['mirror'],'mirror_plus_duplicate':['mirror','duplicate','assertion'],'shuffled_plus_duplicate':['shuffled','duplicate','assertion']}
    rows=[]
    for j,s in enumerate(SC):
        for i in range(8):
            seed=9731+103*j+i
            for f in faults:
                a,start,path=simulate_one(s,seed,f)
                row=dict(scenario=s,seed=seed,fault=f,start=start)
                for label,keys in groups.items():
                    hit=np.flatnonzero(np.any([a[:,names.index(k)]>thresholds[k] for k in keys],axis=0))
                    row[label]=int(hit[0]-start) if len(hit) else None
                rows.append(row)
    with open('confirmation.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    report={}
    for f in faults:
        by={}
        for label in groups:
            hits=[r[label] for r in rows if r['fault']==f and r[label]!=None]
            valid=[v for v in hits if v>=0]
            by[label]=[len(hits),len(hits)-len(valid),len(valid),sum(v<=50 for v in valid),statistics.median(valid)*.02 if valid else None]
        print(f,by);report[f]=by
    Path('confirmation.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':run_holdout()

