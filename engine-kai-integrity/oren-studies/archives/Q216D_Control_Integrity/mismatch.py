"""Additional stress arm. Only the observer has the incorrect confinement time."""
import monitor as m
from pathlib import Path
import json,csv
class Offset(m.Observer):
    def advance(self,u,tau,d):super().advance(u,1.05*tau,d)
if __name__=='__main__':
    m.Observer=Offset
    limits=json.loads(Path('monitor.json').read_text())['thresholds']
    rows=[]
    for j,s in enumerate(m.SC):
        for i in range(8):
            seed=9731+103*j+i
            a,_,_=m.simulate_one(s,seed,'clean')
            rows.append(dict(scenario=s,seed=seed,**{k:int((a[:,m.names.index(k)]>limits[k]).any()) for k in ('ema','cusum','mirror','shuffled','innovation')}))
    with open('mismatch.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print({k:sum(r[k] for r in rows) for k in list(rows[0])[2:]})

