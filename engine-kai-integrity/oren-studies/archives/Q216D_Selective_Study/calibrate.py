from q216d_selective import *
import q216d_fixed as Q
import json
from pathlib import Path
assert DT_SPEED==Q.Thruster.DT and TWO_PI_Q==Q.TWO_PI_Q and PERIOD5==Q.div(TWO_PI_Q,Q.q('0.15'))
def sweep(offsets):
    p=Q.ReprParams();rows={}
    for offset in offsets:
        for i in range(150):
            for k in range(12):
                ts=clock_ts(i,offset*U,k)
                for r in sorted(CHEAP):
                    actual=min(Q.DRAIN_CAP,Q.mul(abs(Q.compute_signal(r,ts,p)),Q.BETA))
                    row=rows.setdefault(r,dict(n=0,original=0,aligned=0,over16=0))
                    row['n']+=1
                    for name in ['original','aligned']:
                        e=abs(actual-expected_drain(r,ts,name=='aligned'))
                        row[name]=max(row[name],e)
                        if name=='original':row['over16']+=e>16
    return rows
train=sweep([0,8,16,24,32,40,48,56])
tol={key:math.ceil(max(v[key] for k,v in train.items() if k!=5)) for key in ['original','aligned']}
data=dict(calibration=train,frozen=tol,stress=sweep([1000,10000,100000,1000000]))
Path('calibration.json').write_text(json.dumps(data,indent=2))
print(data)
