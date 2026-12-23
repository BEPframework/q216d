"""Additional clean traces and cosine-bias cases on separate seeds and phase offsets."""
from circle import *
def run():
    rng=random.Random(33015)
    sums=collections.Counter()
    times=collections.defaultdict(list)
    for s in range(8):
        t=Q.Thruster(39000+s,phase_offset=str(7*s+2))
        for step in range(150):
            old=snap(t);seed=t.rng.s
            k=rng.randrange(12)
            reps=[8-j if z[0] else j for j,z in enumerate(old[k])]
            lanes=[(k,j) for j in idx if reps[j] in (1,2)]
            if lanes:
                bad=copy.deepcopy(t);perturb(bad,lanes);bad.update()
            t.update();new=snap(t)
            modes=['circle','alias','bound']
            rng.shuffle(modes)
            for m in modes:
                a=time.perf_counter_ns();ok=check(old,new,seed,m)
                times[m].append(time.perf_counter_ns()-a)
                assert ok
            sums['honest']+=1
            if not lanes:continue
            sums['has_cosine']+=1
            out=snap(bad)
            if out==new:continue
            sums['changed']+=1
            sums['changed_with_sine']+=3 in reps
            for m in modes:
                sums[m]+=not check(old,out,seed,m)
    result=dict(counts=sums,median_us={m:statistics.median(t)/1000 for m,t in times.items()})
    print(result);Path('holdout.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':run()
