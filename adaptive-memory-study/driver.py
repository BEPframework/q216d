import sys
sys.dont_write_bytecode=True
from study import *
import numpy as np
def mean(rows):
    return {k:(max if k=='bytes' else statistics.mean)(x[k] for x in rows) for k in rows[0]}
def eligible(x):return x['coverage']>=.90 and x['accept']>=.80
def order(x):
    return (max(0,.90-x['coverage'])+max(0,.80-x['accept']),x['false'],-x['accuracy'],x['cpu'])
def analyze(d,comp,valid,pilot,regime):
    avg={a:mean(v) for a,v in d.items()}
    n=len(d['full']);controls=list(dict.fromkeys([comp,'fixed','shuffled','reset']))
    assert all(len(rows)==n for rows in d.values())
    rng=np.random.default_rng(241221)
    idx=rng.integers(n,size=(10000,n),dtype=np.int32)
    tests={}
    for a in ARMS:
        if a=='full':continue
        t={}
        for metric in ('false','coverage','accept','delay','wrong'):
            diff=np.array([x[metric]-y[metric] for x,y in zip(d['full'],d[a])])
            if metric=='false':diff=-diff
            boot=diff[idx].mean(axis=1)
            lo,hi=np.quantile(boot,[.025,.975]);t[metric]=[float(diff.mean()),float(lo),float(hi)]
            if metric=='false':t['simultaneous']=list(map(float,np.quantile(boot,[.025/len(controls),1-.025/len(controls)])))
        x,y=avg['full'],avg[a]
        reasons={'calibration':valid,'coverage_floor':eligible(x) and eligible(y),
           'coverage_matching':abs(t['coverage'][0])<=.01 and t['coverage'][1]>=-.01,
           'acceptance':t['accept'][1]>=-.02,'delay':t['delay'][2]<=1,'false_answers':t['wrong'][2]<=.01,
           'effect':t['false'][0]>=.02 and t['false'][1]>0,'cpu':x['cpu']<=1.1*y['cpu'],'bytes':x['bytes']<=1.1*y['bytes']}
        tests[a]=dict(contrasts=t,criteria=reasons)
    if pilot:
        return {'status':'SMOKE ONLY. No decision.'}
    def ok(a):return all(tests[a]['criteria'].values())
    return dict(regime=regime,comparator=comp,means=avg,tests=tests,
        primary_pass=ok(comp),structural_pass=all(ok(a) and tests[a]['contrasts']['simultaneous'][0]>0 for a in controls))
def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('phase',choices=['pilot','cal','test'])
    arg.add_argument('--out',required=True,type=Path)
    args=arg.parse_args();phase=args.phase;pilot=phase=='pilot';out=args.out
    frozen=json.loads(Path('freeze.json').read_text())
    assert all(digest(Path(f).read_bytes())==v for f,v in frozen.items()),'Protocol changed'
    key='pilot-only' if pilot else os.environ['Q216D_STREAM_SECRET']
    commit=digest(key.encode())
    if not pilot:
        assert len(key)>=24
        reserved=os.environ['Q216D_RESERVED_TEST_SHA256']
        assert len(reserved)==64 and (commit==reserved)==(phase=='test')
    out.mkdir(parents=True,exist_ok=False)
    meta={'phase':phase,'commitment':commit,'code':frozen,'python':sys.version,'numpy':np.__version__,'platform':platform.platform()}
    if phase=='test':
        lock=Path(os.environ['Q216D_LOCK'])
        assert digest(lock.read_bytes())==os.environ['Q216D_LOCK_SHA256']
        calibration=json.loads(lock.read_bytes())
        assert calibration['phase']=='cal' and calibration['code']==frozen and calibration['test_hash']==commit
        meta['lock']=digest(lock.read_bytes())
    elif phase=='cal':meta['test_hash']=reserved
    n={'pilot':2,'cal':64,'test':1024}[phase]
    events=[stream(phase,key,u) for u in range(n)]
    hashes=[digest(json.dumps(e).encode()) for e in events]
    assert len(set(hashes))==n
    meta['streams']=hashes
    with gzip.open(out/'events.jsonl.gz','wt',encoding='utf8') as log:
        for regime in ['labels','hidden']:
            configs={};curve={};chosen={};valid=True
            for arm in ARMS:
                if phase=='test':grid=[calibration[regime]['thresholds'][arm]]
                else:grid=[1.] if arm=='v2' else [.55,.75,.95]
                curve[arm]={};runs={}
                for tune in grid:
                    runs[tune]=[]
                    for u,e in enumerate(events):
                        uid=seed(key,phase,u)
                        row=run(e,arm,tune,uid,regime=='labels',log)
                        if pilot:
                            assert all(0<=row[m]<=1 for m in ['coverage','accuracy','false','wrong','accept'])
                            again=run(e,arm,tune,uid,regime=='labels')
                            assert all(row[k]==again[k] for k in row if k!='cpu')
                            assert hashes[u]==digest(json.dumps(e).encode())
                        runs[tune].append(row)
                    curve[arm][tune]=mean(runs[tune])
                best=min(grid,key=lambda t:order(curve[arm][t]))
                configs[arm]=best;chosen[arm]=runs[best]
                valid=valid and eligible(curve[arm][best])
            if phase=='test':
                comp=calibration[regime]['comparator'];valid=calibration[regime]['eligible']
            else:comp=min(CONV,key=lambda a:order(mean(chosen[a])))
            if pilot:
                analyze(chosen,comp,valid,True,regime)
                meta[regime]='All policies, settings, replay checks and analysis executed. No scientific decision.'
            elif phase=='cal':
                meta[regime]=dict(thresholds=configs,eligible=valid,comparator=comp,curve=curve)
            else:
                write(out/(regime+'_streams.json'),chosen)
                meta[regime]=analyze(chosen,comp,valid,False,regime)
    write(out/'record.json',meta)
    print(phase,'complete',digest((out/'record.json').read_bytes()))
if __name__=='__main__':main()
