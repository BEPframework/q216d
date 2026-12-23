import json
from pathlib import Path
from statistics import median
U=2**32
out=['# Measured 500-step ranges by condition','',
     'Each row contains four seeds, four windows per seed and 12 densities. All ranges are in engine magnitude units.','']
for fname,title in [('normal','Original draw order'),('aligned','Matched per-lane draws')]:
    d=json.loads(Path(fname+'.json').read_text())
    arms=[]
    out+=['## '+title,'','| Switch | Restore | Min | Median | Max | Seed 216 median | 217 | 218 | 219 |',
          '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for s,r in [(True,True),(False,True),(True,False),(False,False)]:
        row=d[f'switch={s},restore={r}']
        a=[[v/U for v in row['raw_ranges'][str(i)]] for i in range(216,220)]
        assert all(len(v)==48 for v in a)
        vals=sum(a,[])
        arms.append(vals)
        assert min(vals)==row['minimum'] and median(vals)==row['median'] and max(vals)==row['maximum']
        out.append('| '+' | '.join(['On' if s else 'Off','On' if r else 'Off']+
                     [f'{v:.5f}' for v in [min(vals),median(vals),max(vals),*map(median,a)]])+' |')
    if fname=='aligned':
        out+=['','### Paired differences','',
            'Each comparison subtracts the disabled condition from the enabled condition for the same seed, block and density.','',
            '| Intervention | Median difference | Positive | Negative | Tied |',
            '|---|---:|---:|---:|---:|']
        for name,i,j in [('Restore with switch on',0,2),('Restore with switch off',1,3),
                         ('Switch with restore on',0,1),('Switch with restore off',2,3)]:
            delta=[x-y for x,y in zip(arms[i],arms[j])]
            out.append(f'| {name} | {median(delta):+.5f} | {sum(x>0 for x in delta)} | {sum(x<0 for x in delta)} | {delta.count(0)} |')
    out+=['']
Path('Results.md').write_text('\n'.join(out),encoding='utf8')
print('\n'.join(out))

