import copy, time, statistics, json, random, collections
from pathlib import Path
import q216d_fixed as Q
# Import the original functions without launching the original full study.
exec(Path('test.py').read_text().split('counts=collections')[0])
def snap(t):
    return view(t),tuple(d.stab for row in t.densities for d in row.dims),t.mag
def guard(pr,out):
    v,m,o=pr
    return bool((pack(v,120)^pack(out[0],120))&(m|o|(((1<<12)-1)<<108)))
def off(t):
    for row in t.densities:
        for d in row.dims:d.sigma=0
def clock():return time.perf_counter_ns()
times=collections.defaultdict(list)
stats=collections.defaultdict(collections.Counter)
rand=random.Random(20261214)
for seed in range(8):
    t=Q.Thruster(1900+seed)
    alt=Q.Thruster(9900+seed)
    silent=Q.Thruster(1900+seed)
    off(silent)
    for step in range(150):
        prev=snap(t)
        a=clock();pr=predict(t);pre=clock()-a
        a=clock();clone=copy.deepcopy(t);cp=clock()-a
        one=copy.deepcopy(t);off(one)
        bad=copy.deepcopy(t);bad.rng.s^=rand.getrandbits(64)
        a=clock();t.update();times['step'].append(clock()-a)
        clean=snap(t)
        a=clock();clone.update();assert snap(clone)==clean;check=clock()-a
        times['repeat_step_and_compare'].append(check)
        times['copy_repeat_compare'].append(cp+check)
        a=clock();alarm=guard(pr,clean) or prev[1]==clean[1];times['guard_motion'].append(pre+clock()-a)
        assert not alarm
        for th in (one,bad,silent,alt):th.update()
        for label,out in [('one_noise',snap(one)),('one_seed',snap(bad)),('long_noise',snap(silent)),('long_seed',snap(alt)),('stale',prev)]:
            row=stats[label]
            row['attempts']+=1
            row['full_changed']+=out!=clean
            row['trits_changed']+=out[0]!=clean[0]
            row['binary_changed']+=pack(out[0],108)!=pack(clean[0],108)
            row['binary_guard']+=bool((pack(pr[0],108)^pack(out[0],108))&(pr[1]|pr[2]))
            row['guard']+=guard(pr,out)
            row['guard_motion']+=guard(pr,out) or prev[1]==out[1]
result=dict(counts=stats,median_us={k:statistics.median(v)/1000 for k,v in times.items()})
print(result)
Path('paired.json').write_text(json.dumps(result,indent=2))
